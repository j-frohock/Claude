"""Sound design, captions and the final 1080x1920 mux. All audio is synthesised here, so nothing needs a licence."""
import subprocess, zlib
import numpy as np

SR = 48000


def env(n, attack=0.005, decay=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / attack) * np.exp(-t / decay)


def sfx(kind, rng):
    n = int(SR * 0.6)
    t, noise = np.arange(n) / SR, rng.standard_normal(n)
    if kind == "click":
        return 0.5 * (np.sin(2 * np.pi * 2100 * t) + 0.5 * noise) * env(n, 0.001, 0.015)
    if kind == "thud":
        return 0.9 * np.sin(2 * np.pi * (70 + 60 * np.exp(-t * 30)) * t) * env(n, 0.002, 0.1)
    if kind == "pop":
        return 0.5 * np.sin(2 * np.pi * (420 + 500 * t) * t) * env(n, 0.002, 0.05)
    if kind == "buzz":
        return 0.25 * np.sign(np.sin(2 * np.pi * 130 * t)) * env(n, 0.005, 0.18)
    if kind == "whoosh":
        k = np.convolve(noise, np.ones(24) / 24, "same")
        return 1.0 * k * np.sin(np.pi * np.minimum(1, t / 0.45)) ** 2
    if kind == "rattle":
        return 0.45 * (np.sin(2 * np.pi * 3300 * t) + np.sin(2 * np.pi * 4700 * t) + 0.4 * noise) * env(n, 0.001, 0.02)
    raise ValueError(f"unknown sound {kind}")


def music(seconds, seed):
    """Quiet plucked bed. Key, tempo and pattern come from the seed, so episodes do not sound alike."""
    rng = np.random.default_rng(seed)
    root, bpm = 110 * 2 ** (rng.integers(0, 8) / 12), rng.integers(92, 118)
    chords = [[0, 7, 12, 16], [9, 16, 21, 24], [5, 12, 17, 21], [7, 14, 19, 23]]
    order, pattern = rng.permutation(4), rng.permutation([0, 1, 2, 3, 2, 1, 3, 2])
    out, step = np.zeros(int(SR * (seconds + 2))), 30 / bpm
    for i in range(int(seconds / step)):
        f = root * 2 ** (chords[order[(i // 8) % 4]][pattern[i % 8]] / 12)
        n, at = int(SR * 0.9), int(i * step * SR)
        t = np.arange(n) / SR
        out[at:at + n] += (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t)) * env(n, 0.004, 0.22)
        if i % 8 == 0:
            out[at:at + n] += 1.3 * np.sin(np.pi * f * t) * env(n, 0.01, 0.4)
    out = out[:int(SR * seconds)]
    out[-int(SR * 0.4):] *= np.linspace(1, 0, int(SR * 0.4))
    return out / max(1e-9, np.abs(out).max())


def mix(ep, tl, voice, voice_sr):
    n = int(SR * tl["duration"])
    v = np.interp(np.arange(int(len(voice) * SR / voice_sr)) * voice_sr / SR, np.arange(len(voice)), voice)
    v = np.pad(v, (0, max(0, n - len(v))))[:n]
    v /= max(1e-9, np.abs(v).max())
    seed = zlib.crc32(ep["id"].encode())
    rng, fx = np.random.default_rng(seed), np.zeros(n + SR)
    starts = {b["id"]: b["start"] for b in tl["beats"]}
    for s in ep.get("sfx", []):
        for k in range(s.get("times", 1)):
            at = int(SR * (starts[s["beat"]] + s.get("at", 0) + k * s.get("every", 0.25)))
            w = sfx(s["kind"], rng) * s.get("gain", 1)
            if at < n:
                fx[at:at + len(w)] += w[:len(fx) - at]
    return np.clip(0.85 * v + 0.075 * music(tl["duration"], seed)[:n] + 0.16 * fx[:n], -1, 1)


def ts(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def ass(tl, y=1370):
    """Word-group captions above the Shorts buttons, one headline per beat at the top."""
    head = """[Script Info]
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Cap,Inter ExtraBold,88,&H00FFFFFF,&H0,&H00101010,&H80000000,0,0,0,0,100,100,-1,0,1,8,3,5,90,150,0,1
Style: Head,Inter ExtraBold,60,&H00101010,&H0,&H0030D5FF,&H0,0,0,0,0,100,100,0,0,3,22,0,8,90,90,215,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    out = [head]
    caps = tl["captions"]
    for i, c in enumerate(caps):
        end = min(caps[i + 1]["start"], c["end"] + 0.25) if i + 1 < len(caps) else c["end"] + 0.2
        out.append(f"Dialogue: 1,{ts(c['start'])},{ts(end)},Cap,,0,0,0,,{{\\pos(520,{y})\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)}}{c['text']}\n")
    for b in tl["beats"]:
        if b["label"]:
            out.append(f"Dialogue: 0,{ts(b['start'])},{ts(b['end'])},Head,,0,0,0,,{{\\fad(120,0)}}{b['label']}\n")
    return "".join(out)


def mux(frames, wav, subs, out, fps):
    vf = (f"scale=1080:1920:flags=lanczos,unsharp=5:5:0.5,vignette=PI/5.5,ass={subs},format=yuv420p")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(fps), "-i", f"{frames}/%05d.jpg", "-i", wav,
                    "-vf", vf, "-af", "acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=2,loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:v", "libx264", "-preset", "medium", "-crf", "22",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out], check=True)
