---
name: wiki-ingest
description: Add a source to the LLM Wiki after comparing it with existing documents.
---

# Wiki Ingest

1. Read the repository `AGENTS.md` before classifying or editing anything.
2. Inspect the supplied source and identify its URL, title, displayed last-modified time, access date, and applicable license.
3. Read the relevant existing wiki pages and check for new claims, duplicate claims, and contradictions.
4. Show the proposed `raw/` destination, wiki pages to create or update, each material change, and any conflicts. Do not modify files until the user confirms this proposal.
5. After confirmation, preserve the source in `raw/` without changing its body; update the relevant wiki pages with citations, then update `wiki/index.md` and put a dated entry at the top of `wiki/log.md`.
6. If the complete source cannot be obtained, do not reconstruct it from snippets. Record the URL and explain what source input is missing.
