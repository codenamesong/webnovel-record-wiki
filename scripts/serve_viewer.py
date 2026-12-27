"""Serve only the built wiki viewer on an available loopback port."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent.parent
WIKI_PAGES = [
    ("사건 흐름", "스토리/사건_흐름.md", "wiki/스토리/사건_흐름.md"),
    ("인물 관계", "인물/인물_관계.md", "wiki/인물/인물_관계.md"),
    ("세계관과 괴담", "설정/세계관과_괴담.md", "wiki/설정/세계관과_괴담.md"),
]


def load_local_env():
    """Load simple KEY=VALUE settings from the ignored project-root .env file."""
    env_file = ROOT / ".env"
    if not env_file.is_file():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            os.environ.setdefault(key, value)


def wiki_search(query):
    """Use the wiki index to choose pages, then return matching source-backed documents."""
    clean = str(query or "").strip()
    if not clean:
        return {"tool": "wiki_search", "query": clean, "documents": []}
    index = (ROOT / "wiki/index.md").read_text(encoding="utf-8").casefold()
    endings = ("에서는", "에게는", "으로는", "이라고", "라고", "에게", "에서", "으로", "까지", "부터", "처럼", "보다", "과", "와", "은", "는", "이", "가", "을", "를", "의", "에", "도", "만")
    stopwords = {"어떤", "무엇", "누구", "무슨", "설명", "알려줘", "알려", "인가", "인가요", "있나요", "있나", "어때", "해줘", "해주세요", "사람", "말", "가장", "최신", "최신화", "최근", "현재", "요즘", "상황", "전개", "진행"}
    terms = []
    for term in re.findall(r"[^\W_]+", clean.casefold(), flags=re.UNICODE):
        ending = next((item for item in endings if len(term) > len(item) + 1 and term.endswith(item)), "")
        term = term[:-len(ending)] if ending else term
        if len(term) > 1 and term not in stopwords and term not in terms:
            terms.append(term)
    if not terms:
        return {"tool": "wiki_search", "query": clean, "documents": []}
    documents = []
    for title, relative, repository_path in WIKI_PAGES:
        if f"]({relative.casefold()})" not in index:
            continue
        path = ROOT / "wiki" / relative
        raw = path.read_text(encoding="utf-8")
        content = re.sub(r"\A---\s.*?---\s*", "", raw, count=1, flags=re.S)
        searchable = content.casefold()
        matched = [term for term in terms if term in searchable or term in title.casefold()]
        if len(matched) < min(2, len(terms)):
            continue
        score = sum(2 for term in terms if term in searchable) + sum(3 for term in terms if term in title.casefold())
        if clean.casefold() in searchable:
            score += 4
        if repository_path == "인물/인물_관계.md" and re.search(r"관계|사람|누구|소속|정체|신분", clean):
            score += 4
        position = 0
        best_coverage = -1
        for term in matched:
            candidate = searchable.find(term)
            while candidate >= 0:
                left = max(0, candidate - 180)
                coverage = sum(1 for other in matched if (nearby := searchable.find(other, left)) >= left and nearby <= candidate + 220)
                if coverage > best_coverage:
                    best_coverage, position = coverage, candidate
                candidate = searchable.find(term, candidate + len(term))
        start = max(0, position - 48)
        excerpt = re.sub(r"\s+", " ", content[start:position + 165]).strip()
        documents.append({"title": title, "path": repository_path, "content": content, "excerpt": excerpt, "score": score})
    documents.sort(key=lambda item: item["score"], reverse=True)
    if documents:
        minimum_relevant_score = max(4, documents[0]["score"] * 0.6)
        documents = [document for document in documents if document["score"] >= minimum_relevant_score]
    return {"tool": "wiki_search", "query": clean, "documents": documents[:2]}


def answer_wiki(question):
    api_key = os.environ.get("UPSTAGE_API_KEY")
    if not api_key:
        return 503, {"error": "UPSTAGE_API_KEY가 없어 로컬 Wiki 검색 결과만 표시합니다."}

    from openai import OpenAI

    tool = {
        "type": "function",
        "name": "wiki_search",
        "description": "wiki/index.md에 등록된 관련 스토리, 인물, 설정 문서를 검색해 전체 문서 본문과 파일 경로를 반환합니다.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "위키에서 검색할 핵심어 또는 질문"}},
            "required": ["query"],
            "additionalProperties": False,
        },
        "strict": True,
    }
    instructions = (
        "먼저 질문에서 조사와 말끝을 떼고 인물명·사건명·핵심 개념 2~4개로 짧게 정리해 wiki_search를 호출하세요. "
        "답은 검색된 위키 내용만 근거로 한국어 1~2문장으로 간결하게 씁니다. 질문을 되풀이하거나 배경 설명을 덧붙이지 마세요. "
        "질문이 이유나 원인을 물으면 위키에 적힌 사건과 조건의 인과관계를 원인으로 직접 답하세요. 원문이 원인을 명시했다면 더 상세한 설명이 없다는 이유로 원인 자체를 미기록 처리하지 마세요. "
        "최신화나 현재 상황 질문에는 자료에서 가장 뒤에 본문이 확인되는 회차와 그 내용을 답하고, 이후 회차가 제목만 있으면 그 범위를 분명히 구분하세요. "
        "관련 파일 경로는 마지막에 한 번만 적습니다. 위키에 없는 내용은 기록에 없다고 짧게 답하고, 소설 지식이나 기억으로 보충하지 마세요."
    )
    client = OpenAI(api_key=api_key, base_url="https://api.upstage.ai/v1")
    model = os.environ.get("WIKI_MODEL", "solar-mini-4-5")
    input_items = [{"role": "user", "content": question}]
    response = client.responses.create(
        model=model,
        instructions=instructions,
        input=input_items,
        tools=[tool],
        tool_choice="required",
    )
    used_documents = []
    called_tools = []
    grounded_documents = []
    for item in response.output:
        if item.type != "function_call":
            continue
        arguments = json.loads(item.arguments)
        result = wiki_search(arguments.get("query", question))
        called_tools.append(item.name)
        for document in result["documents"]:
            if document["path"] not in used_documents:
                used_documents.append(document["path"])
                grounded_documents.append(document)
    if not called_tools:
        return 502, {"error": "모델이 Wiki 검색 도구를 호출하지 않았습니다."}
    evidence = "\n\n".join(
        f"문서: {document['title']}\n파일: {document['path']}\n본문:\n{document['content']}"
        for document in grounded_documents
    ) or "검색된 위키 문서가 없습니다."
    final_instructions = (
        "질문에 한국어로 1~2문장으로 답합니다. 아래에 제공된 위키 자료만 근거로 사용합니다. "
        "질문이 원인을 묻고 자료에 사건·조건과 결과의 연결이 기록되어 있으면 그 연결을 원인으로 답합니다. "
        "원인 사실과 세부 묘사의 부재를 혼동해 원인이 기록되지 않았다고 말하지 마세요. "
        "근거가 없으면 위키에 기록이 없다고 답합니다. 내부 도구 호출, 함수 이름, 특수 토큰, 검색 절차는 출력하지 않습니다. "
        "답변 뒤에 근거 문서 경로를 괄호로 한 번 표시합니다."
    )
    final = client.responses.create(
        model=model,
        instructions=final_instructions,
        input=[{
            "role": "user",
            "content": f"질문: {question}\n\n위키 자료:\n{evidence}",
        }],
    )
    answer = (final.output_text or "").strip()
    if not answer or re.search(r"<\|\s*tool_(?:call|arg|result)", answer, flags=re.IGNORECASE):
        answer = " ".join(document["excerpt"] for document in grounded_documents)
        if not answer:
            answer = "위키에 관련 내용이 기록되어 있지 않습니다."
    return 200, {
        "answer": answer,
        "tools": called_tools,
        "documents": list(dict.fromkeys(used_documents)),
        "model": model,
    }


class ViewerHandler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/api/ask-wiki":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 1 or length > 8000:
                self.send_json(400, {"error": "질문 길이를 확인해 주세요."})
                return
            request = json.loads(self.rfile.read(length))
            question = str(request.get("question", "")).strip()[:1000]
            if not question:
                self.send_json(400, {"error": "질문을 입력해 주세요."})
                return
            status, payload = answer_wiki(question)
            self.send_json(status, payload)
        except Exception as error:
            print(f"Wiki question failed: {type(error).__name__}", flush=True)
            self.send_json(502, {"error": "Wiki 답변을 만들지 못했습니다. 로컬 검색 결과는 계속 사용할 수 있어요."})

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def main():
    load_local_env()
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=0, help="0 selects an unused local port")
    args = parser.parse_args()
    handler = partial(ViewerHandler, directory=str(ROOT / "site"))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    state = ROOT / "outputs/viewer-server.json"
    state.parent.mkdir(exist_ok=True)
    state.write_text(json.dumps({"url": url, "pid": os.getpid()}, indent=2) + "\n", encoding="utf-8")
    print(url, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
