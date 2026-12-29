# Growth plan

## Schedule
Monday, Wednesday and Friday at 5 pm US Eastern.

- Friday late afternoon is the strongest Shorts slot in two 2026 studies: Buffer (1.8 million videos, Shorts and long-form) and SocialPilot (301,000). Monday and Wednesday are there for even spacing.
- Three a week is a judgement: enough to finish the test in three weeks, few enough to keep each video original. No source found gives a proven number for new Shorts channels.
- Keep the time fixed during the test, so results differ because of the video and not the hour. After about 20 videos, use vidIQ's best-time tool on the channel's own data.

## The test: 9 videos, 3 formats, 3 each
| Format | Example |
|---|---|
| hidden-reason | Your tape measure's hook is loose on purpose |
| inside-look | There's a ball inside your spray paint |
| question | Why can you see into a microwave? |

1. Every Sunday, read the results through vidIQ (5 credits). Record each video's views once it is 7 days old in `metrics.csv`. Always 7 days, so older videos don't look better just for being older.
2. Run `factory.py verdict`. It waits for 3 results per format, then compares medians, so one lucky video can't decide it.
3. Outcomes:
   - A video passes 10,000 views: make two of every three videos in the best format and drop the worst.
   - None does: stop, scout, and change the format or niche.
4. Average percentage viewed explains why. Low: the opening or pacing is weak. High with few views: the topic or title is weak.

10,000 is a judgement call, not a YouTube number. Three videos per format can show a big difference, not a small one.

## New niches
- Scout once a month, about 25 vidIQ credits, using the niche-finder skill. The free plan has 150 a month.
- Look for two or more small new channels doing well with the same idea. One hit is luck.
- A new idea that fits "see inside things" gets 3 test videos here. One that doesn't fit needs its own channel: mixed topics confuse viewers and the buyers who come from the videos.
- Never copy another channel's script or footage.
