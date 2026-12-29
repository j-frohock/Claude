#!/usr/bin/env python3
"""Autonomous Shorts factory: script checks -> voice -> render -> sound and captions -> QA -> publish packet.

  factory.py run [episode ...]   build everything that is missing or out of date; safe to stop and restart
  factory.py status              what stage each episode has reached
  factory.py next                rank the idea backlog using results in metrics.csv
  factory.py verdict             what the results so far say to do
  factory.py check               script checks only, no Blender needed
"""
import collections, csv, fcntl, hashlib, json, math, os, shutil, statistics, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT, EPS, READY = (os.path.join(HERE, d) for d in ("out", "episodes", "ready"))
sys.path.insert(0, HERE)
import qa


def load(path):
    with open(path) as f:
        return json.load(f)


def episodes(names=()):
    ids = names or sorted(f[:-5] for f in os.listdir(EPS) if f.endswith(".json"))
    eps = [load(os.path.join(EPS, f"{i}.json")) for i in ids]
    for i, ep in zip(ids, eps):
        if ep["id"] != i:  # a copied id would share output folders and dodge the copy check
            raise ValueError(f"episodes/{i}.json has id {ep['id']!r}; they must match")
    return eps


def digest(*items):
    h = hashlib.sha256()
    for i in items:
        if os.path.exists(i):
            with open(i, "rb") as f:
                h.update(f.read())
        else:
            h.update(i.encode())
    return h.hexdigest()[:16]


class Stage:
    """Skips work whose inputs have not changed. The stamp is written only after success."""

    def __init__(self, folder, name, key, outputs=()):
        self.path, self.key = os.path.join(folder, f".{name}"), key
        self.outputs = [os.path.join(folder, o) for o in outputs]

    def fresh(self):
        return (os.path.exists(self.path) and open(self.path).read() == self.key
                and all(os.path.exists(o) and os.path.getsize(o) for o in self.outputs))

    def clear(self):
        if os.path.exists(self.path):
            os.remove(self.path)

    def done(self):
        with open(self.path, "w") as f:
            f.write(self.key)


def frames_done(folder):
    """Usable frames. Empty files are deleted so the next run renders them again."""
    n = 0
    for f in os.listdir(folder) if os.path.isdir(folder) else []:
        path = os.path.join(folder, f)
        if f.endswith(".jpg") and "tmp" not in f:
            if os.path.getsize(path):
                n += 1
            else:
                os.remove(path)
    return n


def render_key(ep, tl):
    # labels do not affect the picture, so only timing, scene and renderer force a re-render
    return digest(json.dumps([[b["id"], b["start"], b["end"]] for b in tl["beats"]] + [tl["duration"], tl["fps"]]),
                  *(os.path.join(HERE, f) for f in (f"scenes/{ep['scene']}.py", "kit.py", "render.py")))


def silent_beats(audio, sr, tl):
    """Beats whose narration is missing or inaudible, judged before any levelling."""
    out = []
    for b in tl["beats"]:
        part = audio[int(b["start"] * sr):int(b["end"] * sr)]
        if not len(part) or math.sqrt(float((part ** 2).mean())) < 0.01:
            out.append(b["id"])
    return out


def build(ep, others, speak=None):
    """Returns a list of problems; empty means the video is in ready/."""
    d = os.path.join(OUT, ep["id"])
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, ".lock"), "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return ["another run is already building this episode"]
        bad = _build(ep, others, speak)
        if bad:  # never leave an older video looking approved
            for ext in ("mp4", "txt"):
                if os.path.exists(f"{READY}/{ep['id']}.{ext}"):
                    os.remove(f"{READY}/{ep['id']}.{ext}")
        return bad


def _build(ep, others, speak):
    d = os.path.join(OUT, ep["id"])
    p = lambda n: os.path.join(d, n)
    here = lambda n: os.path.join(HERE, n)
    say = lambda m: print(f"[{ep['id']}] {m}", flush=True)
    bad = qa.check_script(ep, others)
    if bad:
        return bad
    spoken = json.dumps([ep["voice"], [(b["id"], b["say"], b.get("label")) for b in ep["beats"]]])

    s1 = Stage(d, "voice", digest(spoken, here("voice.py")), ["voice.wav", "timeline.json"])
    if not s1.fresh():
        import soundfile, voice
        say("voice")
        audio, tl = voice.narrate(ep, speak or voice.kokoro())
        silent = silent_beats(audio, 24000, tl)
        if silent:
            return [f"no audible narration in: {', '.join(silent)}"]
        s1.clear()
        soundfile.write(p("voice.wav"), audio, 24000)
        with open(p("timeline.json"), "w") as f:
            json.dump(tl, f, indent=1)
        s1.done()
    tl = load(p("timeline.json"))
    want = round(tl["duration"] * tl["fps"])

    s2 = Stage(d, "render", render_key(ep, tl))
    if not s2.fresh() or frames_done(p("frames")) != want:
        s2.clear()
        mark = Stage(d, "rendering", s2.key)
        if not mark.fresh():  # leftover frames belong to an older version
            mark.clear()
            if os.path.isdir(p("frames")):
                shutil.rmtree(p("frames"))
            mark.done()
        say(f"render {want} frames")
        subprocess.run([sys.executable, here("render.py"), ep["scene"], p("timeline.json"), p("frames")],
                       check=True, stdout=subprocess.DEVNULL)
        have = frames_done(p("frames"))
        if have != want:
            return [f"rendered {have} of {want} frames"]
        s2.done()

    s3 = Stage(d, "compose", digest(s1.key, s2.key, json.dumps([ep.get("sfx", []), ep.get("caption_y")]), here("compose.py")), ["final.mp4"])
    if not s3.fresh():
        s3.clear()
        import soundfile, compose
        say("sound, captions, export")
        v, sr = soundfile.read(p("voice.wav"))
        soundfile.write(p("mix.wav"), compose.mix(ep, tl, v, sr), compose.SR)
        with open(p("captions.ass"), "w") as f:
            f.write(compose.ass(tl, ep.get("caption_y", 1370)))
        compose.mux(p("frames"), p("mix.wav"), p("captions.ass"), p("final.mp4"), tl["fps"])
        s3.done()

    bad = qa.check_video(p("final.mp4"), tl)
    if not bad:
        packet(ep, p("final.mp4"))
        say("PASSED QA, ready to publish")
    return bad


def packet(ep, video):
    os.makedirs(READY, exist_ok=True)
    tmp = os.path.join(READY, f".{ep['id']}.part")
    shutil.copy(video, tmp)
    with open(os.path.join(READY, f"{ep['id']}.txt"), "w") as f:
        f.write(f"TITLE\n{ep['title']}\n\nDESCRIPTION\n{ep['description']}\n\nTAGS\n{', '.join(ep['tags'])}\n\n"
                "SOURCES (for your own check, and for replying to comments)\n"
                + "".join(f"- {x['claim']}: {x['source']}\n" for x in ep["facts"]))
    os.replace(tmp, os.path.join(READY, f"{ep['id']}.mp4"))  # last, so a video in ready/ is always complete


TRIALS, HIT = 3, 10_000  # videos per format before comparing them; views at 7 days that count as a hit


def rank(backlog, rows, made=(), counts=None):
    """Best next ideas. Each format gets TRIALS videos first (counts = videos made per format), then real views decide."""
    seen = {}
    for r in rows:
        seen.setdefault(r["format"], []).append(math.log10(1 + float(r["views"])))
    every = [v for vs in seen.values() for v in vs]
    mean = sum(every) / len(every) if every else 0.0
    # shrink small samples towards the mean so one lucky video cannot steer the channel
    fmt = {k: (sum(v) + 2 * mean) / (len(v) + 2) for k, v in seen.items()}
    done = {r["episode"] for r in rows} | set(made)
    ideas = [dict(i, score=round(fmt.get(i["format"], mean) + 0.3 * i["buyer_value"], 2)) for i in backlog if i["id"] not in done]
    return sorted(ideas, key=lambda i: (min((counts or {}).get(i["format"], 0), TRIALS), -i["score"]))


def verdict(rows):
    """Rows hold each video's views at 7 days old, so every video is compared at the same age."""
    by = {}
    for r in rows:
        by.setdefault(r["format"], []).append(float(r["views"]))
    lines = [f"{k}: {len(v)} videos, median {statistics.median(v):,.0f} views" for k, v in sorted(by.items(), key=lambda x: -statistics.median(x[1]))]
    if len(by) < 2 or min(map(len, by.values())) < TRIALS:
        return lines + [f"Keep testing: compare formats once each has {TRIALS} results."]
    if max(map(max, by.values())) < HIT:
        return lines + [f"No video reached {HIT:,} views. Scout for a new format or niche before making more."]
    best, worst = (f(by, key=lambda k: statistics.median(by[k])) for f in (max, min))
    return lines + [f"Make two of every three videos {best}, and stop {worst}."]


def metrics():
    path = os.path.join(HERE, "metrics.csv")
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return list(csv.DictReader(f))


def main(argv):
    cmd, names = (argv or ["status"])[0], argv[1:]
    if cmd == "next":
        for i in rank(load(os.path.join(HERE, "backlog.json")), metrics(), [e["id"] for e in episodes()],
                      collections.Counter(e["format"] for e in episodes()))[:5]:
            print(f"{i['score']:5}  {i['title']}  [{i['format']}]  buyers: {i['buyers']}")
        return 0
    if cmd == "verdict":
        print("\n".join(verdict(metrics())))
        return 0
    if cmd not in ("run", "status", "check"):
        print(__doc__)
        return 2
    failed, everything = 0, episodes()
    for ep in episodes(names):
        others = [o for o in everything if o["id"] != ep["id"]]
        if cmd == "status":
            d = os.path.join(OUT, ep["id"])
            n = len(os.listdir(f"{d}/frames")) if os.path.isdir(f"{d}/frames") else 0
            print(f"{ep['id']:18} {'READY' if os.path.exists(f'{READY}/' + ep['id'] + '.mp4') else f'{n} frames'}")
            continue
        try:
            bad = qa.check_script(ep, others) if cmd == "check" else build(ep, others)
        except Exception as e:  # one broken episode must not stop the rest of an unattended run
            bad = [f"{type(e).__name__}: {e}"]
        if bad:
            failed += 1
            print(f"[{ep['id']}] BLOCKED: " + "; ".join(bad), flush=True)
        elif cmd == "check":
            print(f"[{ep['id']}] script ok")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
