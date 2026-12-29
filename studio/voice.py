"""Narration: one offline TTS pass per beat. The timeline it returns drives visuals, captions and sound."""
import os, re
import numpy as np

MODELS = os.environ.get("STUDIO_MODELS", os.path.expanduser("~/.cache/studio"))
GAP, FPS = 0.16, 24


def phrases(line):
    return [p for p in re.split(r"(?<=[,.!?:])\s+", line.strip()) if p]


def chunks(phrase, size=3):
    """Caption groups of up to `size` words, never leaving a lone last word."""
    w = phrase.split()
    out = [w[i:i + size] for i in range(0, len(w), size)]
    if len(out) > 1 and len(out[-1]) == 1:
        out[-1].insert(0, out[-2].pop())
    return [" ".join(x) for x in out]


def trim(a, floor=0.01):
    loud = np.flatnonzero(np.abs(a) > floor)
    return a[max(0, loud[0] - 300): loud[-1] + 1200] if len(loud) else a


def narrate(ep, speak, sr=24000):
    """speak(text, voice) -> mono float samples. Returns (samples, timeline)."""
    audio, beats, caps, t = [], [], [], 0.0
    for b in ep["beats"]:
        start = t
        for ph in phrases(b["say"]):
            a = trim(np.asarray(speak(ph, ep["voice"]), dtype=np.float32))
            dur = len(a) / sr
            cs = chunks(ph)
            n = sum(len(c) + 2 for c in cs)
            at = t
            for c in cs:
                d = dur * (len(c) + 2) / n
                caps.append({"text": c, "start": round(at, 3), "end": round(at + d, 3)})
                at += d
            pad = np.zeros(int(sr * (0.05 if ph.endswith(",") else GAP)), np.float32)
            audio += [a, pad]
            t += dur + len(pad) / sr
        beats.append({"id": b["id"], "start": round(start, 3), "end": round(t, 3), "label": b.get("label", "")})
    return np.concatenate(audio), {"fps": FPS, "duration": round(t + 0.25, 3), "beats": beats, "captions": caps}


def kokoro():
    from kokoro_onnx import Kokoro
    k = Kokoro(f"{MODELS}/kokoro-v1.0.int8.onnx", f"{MODELS}/voices-v1.0.bin")
    return lambda text, voice: k.create(text, voice=voice, speed=1.12, lang="en-us")[0]
