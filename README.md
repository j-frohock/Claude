# Omega stack for Claude Code

One Opus orchestrator, parallel Haiku workers, an unattended loop with safety rails, simulated customers, and five add-on tools. Built from five videos; see [docs/videos.md](docs/videos.md).

## Setup

Needs Claude Code 2.1.324+, Python 3, Node 22+, git, on macOS, Linux or WSL.

1. Run `claude` in this folder and accept the trust prompt. That activates the settings and offers the plugins.
2. Approve the `playwright` MCP server when asked.
3. To use the stack in an existing project: `./install.sh /path/to/project`. It never overwrites your files.

## Daily use

| Command | Use |
|---|---|
| `/omega <goal> - done when <check>` | Multi-step work with you present |
| `/persona-test <url>` | Simulated customers try your app |
| `/niche-finder [topic]` | Find YouTube Shorts niches |
| `/reflect` | Fold lessons into the skills |
| `/impeccable audit`, `/impeccable polish` | UI quality |
| `/council` | Second opinion from Codex or Gemini |
| `/hyperframes` | Make a video from HTML (needs FFmpeg) |
| `/last30days <topic>` | What people are saying now |

## Overnight

1. Give the project tests. `bash omega/gate.sh` must find some; add lint or build steps in `omega/gate.local.sh`.
2. `git switch -c omega/<goal>`, set `goal` in `omega/state.json`, commit.
3. `./omega/loop.sh`. In the morning read `omega/runs/<latest>/summary.md`.

Stop early with `touch omega/STOP`. The machine must stay awake.

Several projects: list their paths in a file, then `python3 omega/omega.py fleet start projects.txt`. To be kept posted, run `/loop 20m python3 omega/omega.py fleet status projects.txt` in Claude Code.

**Rails:** refuses `main`; works only on a clean tree; only green work is committed; pushing is disabled; no MCP connectors (so no mail or drive access); narrow command allowlist; 45-minute timeout; stops at 24 iterations, 10 hours, $20, or 3 failures in a row; stops if the gate, settings or git history are tampered with. Limits are in `omega/config.json`; cost is counted at API list price even on a subscription.

These are guard rails, not a sandbox: allowed test commands run code Claude wrote, with your user's access. For untrusted or sensitive machines, run it in a container or VM.

## Settings worth knowing

- Compaction happens at 40% of the context window. For larger tasks set `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` to `60` in `.claude/settings.json`.
- Plugins are pinned to reviewed commits. Impeccable checks UI files after edits and downloads its checker once; last30days saves briefs when a session stops and asks before reading browser cookies.
