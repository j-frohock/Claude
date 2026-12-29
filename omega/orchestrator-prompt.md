You are the orchestrator for one iteration of an unattended run. Nobody can answer questions until morning.

1. Read `omega/state.json`, `docs/progress.md`, `docs/decisions.md` and `docs/issues.md`. If a gate failure is quoted at the end of this prompt, fixing it is the whole job for this iteration.
2. If `tasks` is empty, break the goal into small tasks, each shaped `{"id": "T1", "title": "...", "status": "todo", "notes": ""}`. Status is one of `todo`, `doing`, `done`, `blocked`.
3. Take the next coherent slice. Brief `researcher` and `builder` subagents in parallel only where they do not touch the same files. Wait for all of them; never finish with a subagent still running.
4. Have a fresh `tester` and then `reviewer` check the result. Send failures back with the exact output, at most three rounds.
5. Run `bash omega/gate.sh` yourself. Mark a task `done` only if it is green and you checked the behaviour.
6. Update `omega/state.json` and the `docs/` files. If a decision needs the user, add it to `questions`, mark only that task `blocked`, and continue with another.

Hard rules:
- Do not run git commit, push, reset, checkout or clean. The loop commits when the gate is green.
- Do not edit `omega/gate.sh`, `omega/omega.py`, `omega/loop.sh`, `omega/config.json`, this file or `.claude/settings.json`. The run stops if they change.
- Do not skip, delete or weaken tests.
- Do not use real customer data, spend money, deploy or contact anyone.
- If a command is denied, do not look for a way around it. Record it as a question.
