# Growth system

```
make 3 videos -> you approve -> post Mon/Wed/Fri 5 pm Eastern -> 7-day results -> monitor.py decide
      ^                                                                                |
      +--- test / scale / refresh: keep going <----------------------------------------+
      +--- switch: activate the next backup niche <------------------------------------+
      +--- scout: search for new niches, then switch <---------------------------------+
```
The Sunday task runs this loop. `python3 studio/monitor.py decide` shows where things stand at any time.

## Rules
| Result | Action |
|---|---|
| Fewer than 3 results in any format | **test**: keep the three formats balanced |
| A video passed 10,000 views in 7 days | **scale**: two of every three videos in the best format, plus a follow-up to the top video |
| All formats tested, nothing passed 10,000 | **switch** to the next backup niche, or **scout** if none is left |
| Last six videos at half the views of the six before | **refresh**: one of every three videos tests the next niche, which takes over if it does better |
| Viewers watch under 70% on average | a note to shorten the opening |

- Every video is judged on its first 7 days, read 9 days after posting because YouTube's numbers arrive late.
- Medians decide, so one lucky video can't.
- 10,000 views and 70% are judgement calls. Three videos per format can show a big difference, not a small one.

## Niches
`niches.json` holds the active niche and the backups. A niche passes when two or more channels that are new (under 120 days) or small (under 30 videos) average 100,000+ views without their biggest hit. Scout when fewer than two backups are left, or when `decide` says so. A niche that doesn't suit "see inside things" needs its own channel.

## Limits
- 50 vidIQ credits a month, logged in `credits.csv`; `monitor.py budget` refuses to go over. A weekly report is 5, a scout about 25.
- vidIQ's free plan allows 3 YouTube uploads a day.
- Never copy another channel's script or footage. Never post the same video on two channels.

## Schedule
Monday, Wednesday and Friday, 5 pm US Eastern. Friday late afternoon is the strongest Shorts slot in Buffer's and SocialPilot's 2026 data. Keep the time fixed during the test. Most fast-growing channels found on 2026-12-30 post 4 or more a week, but two of the best (MindGear, Pixel Unseen) post about 2. Go to five a week once a format wins.
