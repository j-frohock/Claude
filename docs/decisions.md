# Decisions

- Commits happen only when the gate is green, so every overnight commit is a working state.
- Plugins are pinned to commits reviewed on 2026-12-29. Update by changing `ref` in `.claude/settings.json`.
- Personas run as separate processes because parallel subagents may share one Playwright browser.
