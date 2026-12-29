---
name: omega
description: Run a goal through the Omega orchestration - the main model plans and verifies while parallel Haiku subagents research, build, test and review. Use for multi-step work with a clear finish line.
argument-hint: <goal> - done when <check>
---
Goal: $ARGUMENTS

1. **Goal.** Restate it with a check that can be run ("done when all tests pass"). If there is no such check, ask for one.
2. **Memory.** Read `docs/progress.md`, `docs/decisions.md` and `docs/issues.md`.
3. **Plan.** Split into tasks that do not share files. Anything sharing files runs in sequence.
4. **Fan out.** Launch independent tasks together, up to 16 at once, using `researcher` and `builder`. A brief holds: the outcome, files allowed, constraints, the check to run, and what to return. Workers do not see this conversation. Small jobs need one worker or none.
5. **Check each one.** Send finished work to a fresh `tester`, then `reviewer`. On FAIL or REVISE return it to a builder with the exact output. After three failed rounds, do it yourself or record it as blocked.
6. **Verify yourself.** Re-run `bash omega/gate.sh` and the goal's own check. Worker reports are claims, not evidence.
7. **Record.** Update the docs files, including a line in `docs/lessons.md` for anything that went wrong.

For work that should run unattended, use `omega/omega.py run` (see README).
