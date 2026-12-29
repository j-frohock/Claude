# Studio

Turns a script into a finished vertical video with no paid tools: Blender for 3D, Kokoro for the voice, ffmpeg for the edit. Music and sound effects are generated here, so nothing needs a licence.

```
episodes/*.json -> script gate -> voice -> 3D render -> sound + captions -> video gate -> ready/
        ^                                                                                  |
        +---------------- factory.py next  <-  metrics.csv  <-  you publish ---------------+
```

## Run it
```
bash setup.sh                      # once: Blender, voice model
.venv/bin/python factory.py run    # builds whatever is missing; stop and restart any time
.venv/bin/python factory.py next   # what to make next, based on your results
.venv/bin/python factory.py verdict # what the results say: keep testing, double down, or change
```
A 27-second video took about 20 minutes to build on 4 CPU cores.

Finished videos land in `ready/` with a text file holding the title, description, tags and sources.

## Add a video
1. `factory.py next`, then ask Claude: "Make the top idea in the studio backlog."
2. It writes `episodes/<id>.json` (script, sources, sounds) and `scenes/<id>.py` (3D scene with `build()` and `update()`).
3. Check a draft: `.venv/bin/python render.py <id> out/<id>/timeline.json /tmp/draft --draft --every 60`
4. `factory.py run <id>`

The gate refuses scripts without sources, scripts that copy an earlier video, and videos with black frames, frozen pictures, bad loudness or unreadable captions.

## Schedule and testing
See `growth.md`.

## Selling
`sales/gig.md` is the listing and price list. `sales/outreach.md` is how to find the first buyers.
