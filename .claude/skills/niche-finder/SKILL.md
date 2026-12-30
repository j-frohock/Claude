---
name: niche-finder
description: Find monetisable faceless YouTube Shorts niches by locating small new channels with outsized views, then estimating RPM and ranking by how soon the user could start.
argument-hint: "[topic or interests] [country, default US]"
---
Target signal: a **faceless** channel with **under 30 videos** averaging **hundreds of thousands of views**. Few uploads plus high views suggests the format is doing the work, not an existing audience.

## Collect
Preferred, if the vidIQ connector is available (tell the user the credit cost first; searches are about 5 credits each):
- `vidiq_outliers` with `contentType: short`, `publishedWithin: threeMonths`, `maxSubscribers: 100000`, `minViews: 200000`, across 6-10 varied topics.
- `vidiq_get_channels_by_ids`, up to 50 IDs per call, for video counts and total views.

Otherwise use Playwright, which starts isolated (incognito) sessions: open `https://www.youtube.com/shorts?gl=US&hl=en`, look through Shorts for about 10 minutes, and open each candidate's channel page. Stop if YouTube shows a CAPTCHA or sign-in wall; do not work around it. `gl=US` sets the region preference, not your IP address, so results may still lean local.

## Filter
- Keep channels with under 30 videos and average views (total views / video count) of 100,000 or more. Report near misses separately.
- Confirm "faceless" by looking at several thumbnails or videos. Mark it unverified if you could not.
- Drop re-uploads of other people's clips: they rarely monetise.

## Score
When `studio/monitor.py` exists, save the channels as a JSON list (`niche`, `title`, `id`, `created`, `videos`, `views`, `top` = biggest video seen) in `studio/scouting/<date>.json` and run `python3 studio/monitor.py scout <file>`. Check the credit cap first with `monitor.py budget`. Add niches that pass to `studio/niches.json` as `backup`.

## Judge
- RPM: give a range, its basis and a confidence level. It is an estimate; only a channel's owner sees the real figure. Shorts RPM is far below long-form, so never quote long-form RPM for Shorts.
- Monetisable: check YouTube's current Partner Programme thresholds and its reused/inauthentic content policy, with links.
- Startable this week: tools needed, hours per video, skill, cost, legal risk.

## Output
A ranked table: niche, example channels with links, videos, average views, RPM range, monetisation risk, hours per video, start-this-week score out of 10. Then one recommendation, and first five video ideas for it. Save to `docs/niches/<date>.md`.
Say how many channels you checked. One hit is an anecdote; call it a niche only with two or more independent channels.
