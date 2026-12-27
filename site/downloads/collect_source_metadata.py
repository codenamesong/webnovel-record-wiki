"""Collect metadata from the five approved NamuWiki pages without changing RAW files.

Run from the repository with Python's standard library:
    python scripts/collect_source_metadata.py

Public HTML is parsed for its title, time attributes and footer license. Supplied
UUID view URLs are retained. JavaScript is not executed. A failed request is
reported as an error; it is not retried through another host or identity.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urljoin
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent.parent
KNOWN_VIEW_UUIDS = {
    "note-03": "c5832692-3321-4f98-b50a-828117b87da7",
    "note-05": "27f33715-8995-45e3-b0f3-bd58ae19700c",
}


class MetadataParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip_depth = 0
        self.in_title = False
        self.title = []
        self.text = []
        self.times = []
        self.license_links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {"script", "style"}:
            self.skip_depth += 1
        if tag == "title":
            self.in_title = True
        if tag == "time" and attrs.get("datetime"):
            self.times.append(attrs["datetime"])
        href = attrs.get("href", "")
        if tag == "a" and "creativecommons.org/licenses/" in href:
            self.license_links.append(href)

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.skip_depth:
            self.skip_depth -= 1
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.skip_depth:
            return
        if self.in_title:
            self.title.append(data)
        self.text.append(data)


def collect(path):
    header = path.read_bytes().split("========== RAW 본문 시작 ==========\n".encode(), 1)[0].decode("utf-8")
    source_id = re.search(r"^자료 ID: (.+)$", header, re.M).group(1).strip()
    title = re.search(r"^문서 제목: (.+)$", header, re.M).group(1).strip()
    canonical = re.search(r"^문서 URL: (.+)$", header, re.M).group(1).strip()
    uuid = KNOWN_VIEW_UUIDS.get(source_id)
    url = canonical + ("?uuid=" + uuid if uuid else "")
    result = {
        "source_id": source_id,
        "title": title,
        "local_path": path.relative_to(ROOT).as_posix(),
        "requested_url": url,
        "uuid_from_user": uuid,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        request = Request(url, headers={"User-Agent": "LLM-Wiki-coursework/1.0", "Accept": "text/html"})
        with urlopen(request, timeout=20) as response:
            data = response.read(3_000_001)
            result.update(status=response.status, response_url=response.url,
                          content_type=response.headers.get("Content-Type", ""))
        if len(data) > 3_000_000:
            raise ValueError("HTML exceeds the collection limit")
        parser = MetadataParser()
        parser.feed(data.decode("utf-8"))
        html_title = "".join(parser.title).strip()
        if not html_title.startswith(title):
            raise ValueError("Response title does not match the approved document")
        text = re.sub(r"\s+", " ", " ".join(parser.text)).strip()
        begin = text.rfind("이 저작물은")
        attribution_begin = text.find("기여하신 문서의 저작권", begin)
        attribution_end = text.find("나무위키는", attribution_begin)
        if begin < 0 or attribution_begin < 0 or attribution_end < 0 or not parser.license_links:
            raise ValueError("Expected license or attribution footer is missing")
        result.update(
            html_title=html_title,
            html_sha256=sha256(data).hexdigest().upper(),
            html_bytes=len(data),
            time_datetime_attributes=parser.times,
            license_text=text[begin:attribution_begin].strip(),
            attribution_text=text[attribution_begin:attribution_end].strip(),
            license_url=urljoin(url, parser.license_links[-1]),
            raw_body_changed=False,
        )
    except Exception as error:
        result["error"] = f"{type(error).__name__}: {error}"
    return result


def main():
    paths = sorted((ROOT / "raw").glob("*/*.txt"))
    if len(paths) != 5:
        raise SystemExit("Expected exactly five approved source files")
    before = {p: sha256(p.read_bytes()).digest() for p in paths}
    with ThreadPoolExecutor(max_workers=3) as executor:
        results = sorted(executor.map(collect, paths), key=lambda item: item["source_id"])
    if any(sha256(p.read_bytes()).digest() != digest for p, digest in before.items()):
        raise SystemExit("A RAW file changed during read-only collection")
    output = ROOT / "outputs/source_metadata.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for result in results:
        print(json.dumps({key: result.get(key) for key in (
            "source_id", "status", "html_title", "time_datetime_attributes", "license_url", "error"
        )}, ensure_ascii=False))
    print("Evidence:", output.relative_to(ROOT))
    if any("error" in item for item in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
