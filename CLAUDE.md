# Working agreement

The main model orchestrates; Haiku subagents in `.claude/agents/` do the legwork.

- Start by reading `docs/progress.md`, `docs/decisions.md` and `docs/issues.md`.
- For multi-step work use `/omega`. Do small changes directly; delegation costs more than it saves there.
- Work is done when `bash omega/gate.sh` exits 0 and you ran it yourself. A subagent's report is not proof.
- Never weaken a test, the gate, or the rails in `omega/` to make something pass.
- Ask before pushing, deploying, spending money or messaging anyone.
- Before stopping, update `docs/`: progress (what changed, what is next), decisions (choice and why), issues (open problems), lessons (what went wrong). Keep them short; replace stale lines.
- Suggest `/reflect` after a long session.
