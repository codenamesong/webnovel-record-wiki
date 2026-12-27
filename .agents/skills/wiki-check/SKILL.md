---
name: wiki-check
description: Find source, link, index, and consistency problems in the LLM Wiki.
---

# Wiki Check

1. Read `AGENTS.md` and `wiki/index.md`.
2. Check every wiki document for required OKF front matter, source IDs, source footnotes, and a matching entry in the index.
3. Check wiki links and source paths for missing targets.
4. Compare claims across related wiki pages and source records; list contradictions without silently resolving them.
5. Show findings grouped by file and severity. After the user confirms changes that alter content, fix approved issues and update `wiki/index.md` and `wiki/log.md`.
