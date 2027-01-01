"""Find cited passages in the Markdown pages linked from the wiki index."""

import re
from pathlib import Path
from unicodedata import normalize

from markdown_it import MarkdownIt
from pydantic import BaseModel


MARKDOWN = MarkdownIt("commonmark").enable("table")
FRONT_MATTER = re.compile(r"\A---\n.*?\n---\n", re.S)
FOOTNOTE = re.compile(r"^\[\^([^\]\n]+)\]:[ \t]*(.*(?:\n[ \t]+[^\n]+)*)", re.M)
FOOTNOTE_REF = re.compile(r"\[\^([^\]\n]+)\]")
SOURCE_REF = re.compile(r"\[(note-\d+)\]\([^)]+\)")
SOURCE_ROW = re.compile(
    r"^\|\s*(note-\d+)\s*\|\s*\[([^\]]+)\]\([^)]+\)\s*\|[^|]+"
    r"\|\s*\[[^\]]+\]\((https://namu\.wiki/[^\s)]+)\)",
    re.M,
)
ENDINGS = (
    "에서는", "에게는", "으로는", "이라고", "라고", "에게", "에서", "으로", "까지", "부터",
    "처럼", "보다", "과", "와", "은", "는", "이", "가", "을", "를", "의", "에", "도", "만",
)
STOPWORDS = {
    "어떤", "무엇", "누구", "무슨", "설명", "알려줘", "알려", "인가", "인가요", "있나요", "있나",
    "어때", "해줘", "해주세요", "사람", "말", "가장", "최신", "최신화", "최근", "현재", "요즘",
    "상황", "전개", "진행",
}
RESULT_LIMIT = 8


class Source(BaseModel):
    id: str
    title: str
    url: str


class Citation(BaseModel):
    note: str
    sources: list[Source]


class Passage(BaseModel):
    title: str
    wiki_path: str
    section: str
    excerpt: str
    citations: list[Citation]


def plain_text(markdown: str) -> str:
    content = FOOTNOTE_REF.sub("", markdown)
    children = MARKDOWN.parseInline(content)[0].children or []
    parts = [
        " " if token.type in {"softbreak", "hardbreak"} else token.content
        for token in children
        if token.type in {"text", "code_inline", "softbreak", "hardbreak"}
    ]
    return " ".join("".join(parts).split())


def cited_passages(markdown: str, wiki_path: str, sources: dict[str, Source]) -> list[Passage]:
    notes = dict(FOOTNOTE.findall(markdown))
    body = FOOTNOTE.sub("", FRONT_MATTER.sub("", markdown))
    title = Path(wiki_path).stem.replace("_", " ")
    section = title
    passages = []
    heading_level = None
    row: list[str] | None = None

    for token in MARKDOWN.parse(body):
        if token.type == "tr_open":
            row = []
        elif token.type == "inline" and row is not None:
            row.append(token.content)
        elif token.type == "tr_close" and row is not None:
            passages.append((title, section, " / ".join(row)))
            row = None
        elif token.type == "heading_open":
            heading_level = token.tag
        elif token.type == "heading_close":
            heading_level = None
        elif token.type == "inline":
            if heading_level is not None:
                section = plain_text(token.content)
                if heading_level == "h1":
                    title = section
            else:
                passages.append((title, section, token.content))

    results = []
    for title, section, text in passages:
        keys = dict.fromkeys(FOOTNOTE_REF.findall(text))
        citations = []
        for key in keys:
            note = notes[key]
            source_ids = dict.fromkeys(SOURCE_REF.findall(note))
            if not source_ids:
                continue
            citations.append(Citation(note=plain_text(note), sources=[sources[id_] for id_ in source_ids]))
        if citations:
            results.append(Passage(
                title=title, wiki_path=wiki_path, section=section, excerpt=plain_text(text), citations=citations,
            ))
    return results


def load_passages(root: Path) -> list[Passage]:
    wiki = root / "wiki"
    index = (wiki / "index.md").read_text(encoding="utf-8")
    source_list = (root / "raw/sources.md").read_text(encoding="utf-8")
    sources = {id_: Source(id=id_, title=title, url=url) for id_, title, url in SOURCE_ROW.findall(source_list)}
    passages = []
    for relative in dict.fromkeys(re.findall(r"\]\(([^)\s#]+\.md)(?:#[^)]*)?\)", index)):
        path = (wiki / relative).resolve()
        if not path.is_relative_to(wiki) or path.parent == wiki:
            continue
        passages.extend(cited_passages(path.read_text(encoding="utf-8"), path.relative_to(root).as_posix(), sources))
    if not passages:
        raise ValueError("위키 목차에서 출처가 달린 검색 문단을 찾지 못했습니다.")
    return passages


def search_passages(query: str, passages: list[Passage]) -> list[Passage]:
    phrase = " ".join(normalize("NFC", query).casefold().split())
    terms = set()
    for word in re.findall(r"[^\W_]+", phrase):
        ending = next((item for item in ENDINGS if len(word) > len(item) + 1 and word.endswith(item)), "")
        term = word[:-len(ending)] if ending else word
        if len(term) > 1 and term not in STOPWORDS:
            terms.add(term)
    if not terms:
        return []

    ranked = []
    for passage in passages:
        excerpt = normalize("NFC", passage.excerpt).casefold()
        heading = normalize("NFC", f"{passage.title} {passage.section}").casefold()
        in_text = {term for term in terms if term in excerpt}
        in_heading = {term for term in terms if term in heading}
        if len(in_text | in_heading) < min(2, len(terms)):
            continue
        score = 3 * len(in_text) + len(in_heading) + 4 * (phrase in excerpt)
        ranked.append((score, passage))
    ranked.sort(key=lambda result: result[0], reverse=True)
    return [passage for _, passage in ranked[:RESULT_LIMIT]]
