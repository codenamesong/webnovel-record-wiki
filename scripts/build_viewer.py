"""Build a self-contained, offline browser viewer from the existing wiki."""

from datetime import datetime
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import posixpath
import re
from urllib.parse import quote, unquote, urlsplit

from markdown_it import MarkdownIt


ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
DOCS = {
    "wiki/index.md": ("index", "위키 목차", "안내"),
    "wiki/스토리/사건_흐름.md": ("story", "사건 흐름", "스토리"),
    "wiki/인물/인물_관계.md": ("people", "인물 관계", "인물"),
    "wiki/설정/세계관과_괴담.md": ("world", "세계관과 괴담", "설정"),
    "raw/sources.md": ("sources", "원본 자료와 대조", "출처"),
    "wiki/log.md": ("log", "변경 기록", "기록"),
}


def slug(text):
    return re.sub(r"[^\w\s-]", "", text.lower()).replace(" ", "-")


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def render(text, current, sources):
    text = re.sub(r"\A---\n.*?\n---\n", "", text, count=1, flags=re.S)
    text = re.sub(r"\A\s*# [^\n]+\n", "", text, count=1)
    definitions = dict(re.findall(r"^\[\^([\w-]+)\]: (.*)$", text, re.M))
    text = re.sub(r"^\[\^[\w-]+\]: .*\n?", "", text, flags=re.M)
    order = []
    references = []

    def reference(match):
        key = match.group(1)
        if key not in order:
            order.append(key)
        references.append(key)
        return f"WIKIFOOTNOTEREF{len(references)}END"

    text = re.sub(r"\[\^([\w-]+)\]", reference, text)
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    sections = []

    def heading(tokens, index, options, env):
        title = tokens[index + 1].content
        anchor = slug(title)
        tokens[index].attrSet("id", anchor)
        sections.append({"id": anchor, "title": title, "level": int(tokens[index].tag[1:])})
        return md.renderer.renderToken(tokens, index, options, env)

    def link(tokens, index, options, env):
        token = tokens[index]
        target = token.attrGet("href") or ""
        if target.startswith(("https://", "http://")):
            token.attrSet("target", "_blank")
            token.attrSet("rel", "noopener noreferrer")
        elif not target.startswith("#"):
            split = urlsplit(target)
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(current), unquote(split.path)))
            if resolved in DOCS:
                doc_id = DOCS[resolved][0]
                route = f"#doc/{doc_id}"
                if split.fragment:
                    route += "?anchor=" + quote(unquote(split.fragment))
                token.attrSet("href", route)
            elif resolved in sources:
                token.attrSet("href", "#source/" + sources[resolved])
            elif resolved == "위키_열기.html":
                token.attrSet("href", "#home")
            elif resolved == "README.md":
                token.attrSet("href", "downloads/README.md")
                token.attrSet("download", "README.md")
            elif resolved.endswith("browser-test-report.json"):
                token.attrSet("href", "downloads/browser-test-report.json")
                token.attrSet("download", "browser-test-report.json")
            elif resolved.endswith("collect_source_metadata.py"):
                token.attrSet("href", "downloads/collect_source_metadata.py")
                token.attrSet("download", "collect_source_metadata.py")
            elif resolved.endswith("source_metadata.json"):
                token.attrSet("href", "downloads/source_metadata.json")
                token.attrSet("download", "source_metadata.json")
        return md.renderer.renderToken(tokens, index, options, env)

    md.renderer.rules["heading_open"] = heading
    md.renderer.rules["link_open"] = link
    html = md.render(text)
    occurrences = {}
    for placeholder, key in enumerate(references, 1):
        occurrences[key] = occurrences.get(key, 0) + 1
        ref_id = "ref-" + key + ("-" + str(occurrences[key]) if occurrences[key] > 1 else "")
        number = order.index(key) + 1
        html = html.replace(f"WIKIFOOTNOTEREF{placeholder}END", f'<a class="footnote-ref" id="{ref_id}" href="#fn-{key}" aria-label="출처 각주 {number}"><sup>{number}</sup></a>')
    if order:
        html += '<section class="footnotes" aria-label="출처 각주"><h2 id="source-footnotes">출처 각주</h2><ol>'
        for key in order:
            if key not in definitions:
                raise ValueError("Missing footnote: " + key)
            html += f'<li id="fn-{key}">{md.render(definitions[key])}<a class="backref" href="#ref-{key}">본문으로 ↑</a></li>'
        html += "</ol></section>"
    plain = PlainText()
    searchable = html.split('<section class="footnotes"', 1)[0]
    plain.feed(re.sub(r'<a class="footnote-ref"[^>]*>.*?</a>', '', searchable, flags=re.S))
    return html, " ".join(plain.parts), sections


def main():
    SITE.mkdir(exist_ok=True)
    paths = sorted((ROOT / "raw").glob("*/*.txt"))
    sources = {}
    raw = []
    for path in paths:
        text = path.read_bytes().decode("utf-8")
        header = text.split("========== RAW 본문 시작 ==========", 1)[0]
        sid = re.search(r"^자료 ID: (.+)$", header, re.M).group(1).strip()
        title = re.search(r"^문서 제목: (.+)$", header, re.M).group(1).strip()
        version_label = re.search(r"^버전 식별자: (.+)$", header, re.M).group(1).strip()
        revision_match = re.search(r"r\d+", version_label)
        revision = revision_match.group() if revision_match else version_label
        digest_match = re.search(r"^(?:원본 첨부 파일|사용자 제공 본문) SHA-256: (.+)$", header, re.M)
        digest = digest_match.group(1).strip() if digest_match else "미기록"
        sources[path.relative_to(ROOT).as_posix()] = sid
        raw.append({"id": sid, "title": title, "label": path.parent.name, "revision": revision, "hash": digest, "text": text, "filename": path.name, "lines": len(text.splitlines())})
    docs = {}
    for path, (did, title, category) in DOCS.items():
        html, plain, sections = render((ROOT / path).read_text(encoding="utf-8"), path, sources)
        docs[did] = {"id": did, "title": title, "category": category, "html": html, "text": plain, "sections": sections}
    index = (ROOT / "wiki/index.md").read_text(encoding="utf-8")
    questions = []
    for match in re.finditer(r"### 질문 (\d) — (답 있음|답 없음)\n(.*?)(?=\n### 질문|\Z)", index, re.S):
        number, state, body = match.groups()
        q = re.search(r"\*\*(.+?)\*\*", body).group(1)
        answer = body.split("**", 2)[2].strip().replace("기대 답변:", "답변:", 1)
        html, _, _ = render(answer, "wiki/index.md", sources)
        questions.append({"id": number, "known": state == "답 있음", "question": q, "html": html})
    assert len(raw) >= 5 and len(questions) == 3
    payload = {"builtAt": datetime.now().astimezone().isoformat(), "docs": docs, "sources": raw, "questions": questions}
    serialized = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    (SITE / "wiki-data.js").write_text("window.WIKI_DATA = " + serialized + ";\n", encoding="utf-8")
    (SITE / "record-data.js").unlink(missing_ok=True)
    (SITE / "downloads").mkdir(exist_ok=True)
    for name, original in [("collect_source_metadata.py", ROOT / "scripts/collect_source_metadata.py"), ("source_metadata.json", ROOT / "outputs/source_metadata.json"), ("README.md", ROOT / "README.md"), ("browser-test-report.json", ROOT / "outputs/browser-test-report.json")]:
        (SITE / "downloads" / name).write_bytes(original.read_bytes())
    print(f"Built offline viewer: {len(docs)} document views, {len(raw)} sources, {len(questions)} questions")


if __name__ == "__main__":
    main()
