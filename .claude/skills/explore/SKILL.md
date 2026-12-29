---
name: explore
description: How to answer a codebase question quickly without reading everything. Used by the researcher agent.
---
1. Read `CLAUDE.md` and `docs/decisions.md`; the answer may already be recorded.
2. Glob for structure, grep for the symbol, then read only the matching ranges.
3. Follow callers as well as the definition.
4. Stop when the question is answered. Report in under 300 words.
