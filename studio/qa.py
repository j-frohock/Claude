"""Release gate. A video that fails any check never reaches the publish folder."""
import difflib, json, re, subprocess

SOUNDS = {"click", "thud", "pop", "buzz", "whoosh", "rattle"}


def check_script(ep, others=()):
    """Checks that need no video. `others` are the already accepted episodes."""
    bad = []
    if not ep.get("beats") or any(not b["say"].strip() for b in ep["beats"]):
        return ["every beat needs narration"]
    say = " ".join(b["say"] for b in ep["beats"])
    beats = {b["id"] for b in ep["beats"]}
    for s in ep.get("sfx", []):  # catch typos now, not after the render
        if s["beat"] not in beats or s["kind"] not in SOUNDS:
            bad.append(f"unknown sound cue: {s['kind']} at {s['beat']}")
    if not ep.get("facts") or any(not f.get("source") for f in ep["facts"]):
        bad.append("every fact needs a source")
    if not 0 < len(ep["title"]) <= 100:
        bad.append("title must be 1-100 characters")
    if re.search(r"[<>]", ep["title"] + ep["description"]):
        bad.append("YouTube rejects < and > in titles and descriptions")
    if not 40 <= len(say.split()) <= 150:
        bad.append(f"script is {len(say.split())} words, want 40-150")
    if len(ep["beats"][0]["say"].split()) > 22:
        bad.append("opening beat is too slow")
    for b in ep["beats"]:
        if len(b.get("label", "")) > 28:
            bad.append(f"label too wide: {b['label']}")
    for o in others:
        r = difflib.SequenceMatcher(None, say.split(), " ".join(b["say"] for b in o["beats"]).split(), autojunk=False).ratio()
        if r > 0.5:  # YouTube refuses to monetise templated, repetitive uploads
            bad.append(f"script is {r:.0%} the same as {o['id']}")
    return bad


def check_video(path, tl):
    bad = []
    p = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]))
    v = next((s for s in p["streams"] if s["codec_type"] == "video"), None)
    if not v or not any(s["codec_type"] == "audio" for s in p["streams"]):
        return ["needs one video and one audio stream"]
    if (v["width"], v["height"]) != (1080, 1920):
        bad.append(f"size is {v['width']}x{v['height']}")
    dur = float(p["format"]["duration"])
    if not 12 <= dur <= 60 or abs(dur - tl["duration"]) > 0.3:
        bad.append(f"duration {dur:.1f}s, timeline {tl['duration']:.1f}s")
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vf", "blackdetect=d=0.1:pix_th=0.05,freezedetect=n=0.0003:d=2.5",
                          "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    if "black_start" in log:
        bad.append("contains black frames")
    if "freeze_start" in log:
        bad.append("picture freezes for over 2.5s")
    lufs, peak = float(re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", log)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", log)[-1])
    if not -16.5 <= lufs <= -12.5:
        bad.append(f"loudness {lufs} LUFS, want about -14")
    if peak > -0.5:
        bad.append(f"audio peak {peak} dB is clipping")
    fast = [c["text"] for c in tl["captions"] if len(c["text"]) / max(0.01, c["end"] - c["start"]) > 32]
    if fast:
        bad.append(f"captions too fast to read: {fast[:3]}")
    return bad
