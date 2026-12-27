"""Regression checks for offline rendering, source integrity and citation routing."""

from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_viewer", ROOT / "scripts/build_viewer.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.anchors = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "a":
            self.anchors.append(attrs)


class ViewerTests(unittest.TestCase):
    def test_repeated_footnotes_have_unique_ids_and_valid_backlinks(self):
        html, _, _ = builder.render("본문[^a]와 반복[^a].\n\n[^a]: 같은 출처입니다.\n", "wiki/test.md", {})
        elements = Elements()
        elements.feed(html)
        self.assertEqual(len(elements.ids), len(set(elements.ids)))
        self.assertIn("ref-a", elements.ids)
        self.assertIn("ref-a-2", elements.ids)
        self.assertEqual(elements.ids.count("fn-a"), 1)
        for anchor in elements.anchors:
            self.assertIn(anchor["href"][1:], elements.ids)

    def test_raw_html_is_escaped_and_source_links_are_routed(self):
        html, _, _ = builder.render('<script>window.bad=true</script>\n\n[원문](../../raw/인물/note-03.txt) · [외부](https://namu.wiki/)', "wiki/인물/인물_관계.md", {"raw/인물/note-03.txt": "note-03"})
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn('href="#source/note-03"', html)
        self.assertIn('rel="noopener noreferrer"', html)

    def test_built_data_preserves_every_raw_file(self):
        data = self.load_data()
        self.assertEqual(len(data["sources"]), 5)
        categories = {"작품", "줄거리", "인물", "설정", "괴담"}
        self.assertEqual({source["label"] for source in data["sources"]}, categories)
        for source in data["sources"]:
            original = (ROOT / "raw" / source["label"] / source["filename"]).read_bytes()
            self.assertEqual(source["text"].encode("utf-8"), original)

    def test_real_document_anchors_and_question_states(self):
        data = self.load_data()
        self.assertEqual([q["known"] for q in data["questions"]], [True, True, False])
        self.assertIn("최종 결말", data["questions"][2]["question"])
        self.assertIn("확정할 답이 없습니다", data["questions"][2]["html"])
        for doc in data["docs"].values():
            elements = Elements()
            elements.feed(doc["html"])
            self.assertEqual(len(elements.ids), len(set(elements.ids)), doc["title"])
            for anchor in elements.anchors:
                href = anchor.get("href", "")
                if href.startswith(("#fn-", "#ref-")):
                    self.assertIn(href[1:], elements.ids)

    @staticmethod
    def load_data():
        text = (ROOT / "site/wiki-data.js").read_text(encoding="utf-8")
        return json.loads(text.removeprefix("window.WIKI_DATA = ").removesuffix(";\n"))


if __name__ == "__main__":
    unittest.main()
