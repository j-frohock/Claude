# What the videos said, and what was built

Read from the burned-in captions and on-screen graphics, sampled every second or faster. The audio itself was not transcribed.

| Video | Advice | Here |
|---|---|---|
| @murphmaxxing, "God mode (Omega setup)" | Opus on extra effort plans, briefs and verifies; Haiku agents research, build, test, review, up to 16 at once; verification loops and a goal; auto-compact at 40% (60% for larger tasks); folder system; self-improving skills | `CLAUDE.md`, `docs/`, `.claude/agents/`, `.claude/skills/`, `/omega`, `/reflect`, `.claude/settings.json` |
| @maximustohimself, day 31.9 | Overnight loop on 5 projects: read state, launch Opus, Haiku swarm, commit, gate. Rails: no push, no reset --hard, no sudo, 45-minute timeout, STOP file. A Grok bot checks every 20 minutes and summarises at 8 AM | `omega/` (`run`, `fleet`, `status`, summary) |
| @maximustohimself, day 43.8 | NVIDIA NOCA gives agents full desktops; each plays a different customer and reports where and why it gave up. Validate, grow, automate | `/persona-test`, `personas/`, `omega.py personas` |
| @chase_ai_, "5 free plugins" | Impeccable, Claudex Loop, Playwright MCP, HyperFrames, Last 30 Days | Plugins in `.claude/settings.json`, Playwright in `.mcp.json` |
| @raunaqaroraa, "Make Claude find your niche" | Incognito YouTube Shorts, US region, 10 minutes; save faceless channels under 30 videos averaging hundreds of thousands of views; estimate RPM; rank by what you could start this week | `/niche-finder` |

## Where this differs, and why

- **Models.** The videos say Opus 5.5. The `opus` alias now resolves to Opus 5.6 and `haiku` to Haiku 5.5, so aliases are used.
- **Gate before commit.** The video commits, then tests. Here only green work is committed.
- **Effort.** Day 31.9 used `max`; the default here is `xhigh`, as in the Omega video. Change it in `omega/config.json`.
- **Grok.** Not used. It only supervised, so `fleet status` plus `/loop 20m` covers that, and any always-on machine can host the loop.
- **NOCA.** Not installed. It is experimental, needs a machine that can run virtual machines, and its standard setup needs an NVIDIA API key. Isolated browsers cover web apps. Consider NOCA only for testing desktop software: <https://github.com/NVIDIA/NOCA>.
- **Claudex Loop** has been renamed Council. Use `/council`; it needs the Codex or Gemini CLI, signed in, for a second opinion from another company's model.

## Claims to treat with care

- "1,500 agents for around $9" was not verified. Our two-function test cost $0.56 at list price.
- "Infinite beta testers": simulated customers find broken flows, not demand. They do not validate a business.
- RPM figures from the niche method are estimates. YouTube shows real RPM only to the channel's owner.
