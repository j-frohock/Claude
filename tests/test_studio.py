"""Studio logic that needs neither Blender nor the voice model."""
import json, os, sys
import pytest

np = pytest.importorskip("numpy")
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studio")
sys.path.insert(0, ROOT)
import compose, factory, qa, voice

EPISODES = factory.episodes()


def fake(text, _voice):
    return np.concatenate([np.zeros(4000), np.ones(2400 * len(text.split())) * 0.5, np.zeros(4000)])


def test_shipped_episodes_pass_the_script_gate():
    for ep in EPISODES:
        assert qa.check_script(ep, [o for o in EPISODES if o is not ep]) == [], ep["id"]


def test_every_allowed_sound_exists_and_typos_are_caught_early():
    for kind in qa.SOUNDS:
        assert len(compose.sfx(kind, np.random.default_rng(0)))
    ep = dict(EPISODES[0], sfx=[{"beat": "nope", "at": 0, "kind": "click"}])
    assert qa.check_script(ep) == ["unknown sound cue: click at nope"]


def test_captions_say_exactly_the_script_and_never_overlap():
    for ep in EPISODES:
        audio, tl = voice.narrate(ep, fake)
        said = " ".join(c["text"] for c in tl["captions"]).split()
        assert said == " ".join(b["say"] for b in ep["beats"]).split()
        for a, b in zip(tl["captions"], tl["captions"][1:]):
            assert a["start"] < a["end"] <= b["start"] + 0.002
        assert abs(len(audio) / 24000 - tl["beats"][-1]["end"]) < 0.01
        assert [b["id"] for b in tl["beats"]] == [b["id"] for b in ep["beats"]]


def test_gate_blocks_unsourced_and_templated_scripts():
    ep = json.loads(json.dumps(EPISODES[0]))
    ep["facts"][0]["source"] = ""
    assert "every fact needs a source" in qa.check_script(ep)
    clone = dict(EPISODES[0], id="clone")
    assert any("the same as" in b for b in qa.check_script(clone, [EPISODES[0]]))


def test_mix_is_full_length_and_never_clips():
    ep = EPISODES[0]
    audio, tl = voice.narrate(ep, fake)
    m = compose.mix(ep, tl, audio, 24000)
    assert len(m) == int(compose.SR * tl["duration"]) and np.abs(m).max() <= 1


def test_ranking_follows_results_but_not_one_lucky_video():
    ideas = [{"id": "a", "format": "x", "buyer_value": 0}, {"id": "b", "format": "y", "buyer_value": 0}]
    rows = [{"episode": f"p{i}", "format": f, "views": v} for i, (f, v) in enumerate([("x", 9000), ("x", 12000), ("x", 8000), ("y", 90), ("y", 200)])]
    assert [i["id"] for i in factory.rank(ideas, rows)] == ["a", "b"]
    lucky = factory.rank(ideas, [{"episode": "p", "format": "y", "views": 1_000_000}] + rows[:3])
    assert abs(lucky[0]["score"] - lucky[1]["score"]) < 1
    assert factory.rank([dict(ideas[0], id="p0")], rows) == []
    assert [i["id"] for i in factory.rank(ideas, rows, made=["a"])] == ["b"]  # already produced, not yet published


def test_every_format_gets_a_fair_trial_before_results_decide():
    ideas = [{"id": "a", "format": "x", "buyer_value": 0}, {"id": "b", "format": "y", "buyer_value": 0}]
    rows = [{"episode": "p", "format": "x", "views": 90_000}, {"episode": "q", "format": "y", "views": 50}]
    assert factory.rank(ideas, rows, counts={"x": 2, "y": 1})[0]["id"] == "b"
    assert factory.rank(ideas, rows, counts={"x": 3, "y": 3})[0]["id"] == "a"
    many = lambda x, y: [{"format": f, "views": v} for f, v in [("x", x)] * 3 + [("y", y)] * 3]
    assert "Keep testing" in factory.verdict([])[-1] and "Keep testing" in factory.verdict(many(9e4, 50)[:5])[-1]
    assert "Scout" in factory.verdict(many(9_000, 50))[-1]
    assert "two of every three videos x, and stop y" in factory.verdict(many(90_000, 50))[-1]


def test_stage_reruns_only_when_inputs_change(tmp_path):
    s = factory.Stage(str(tmp_path), "render", factory.digest("one"))
    assert not s.fresh()
    s.done()
    assert s.fresh()
    assert not factory.Stage(str(tmp_path), "render", factory.digest("two")).fresh()


@pytest.fixture
def studio(tmp_path, monkeypatch):
    """A factory whose renderer writes one small file per frame, and whose export and video gate are stubs."""
    if "soundfile" not in sys.modules:  # plain numpy files stand in for WAVs where the audio library is missing
        import types
        monkeypatch.setitem(sys.modules, "soundfile", types.SimpleNamespace(
            write=lambda p, a, sr: np.save(open(p, "wb"), a), read=lambda p: (np.load(open(p, "rb")), 24000)))
    for name in ("OUT", "READY"):
        monkeypatch.setattr(factory, name, str(tmp_path / name))
    calls = {"render": 0, "limit": None, "empty": None}

    def render(cmd, **_):
        calls["render"] += 1
        tl, frames = json.load(open(cmd[3])), cmd[4]
        os.makedirs(frames, exist_ok=True)
        for i in range(round(tl["duration"] * tl["fps"])):
            if calls["limit"] is not None and i >= calls["limit"]:
                raise KeyboardInterrupt
            path = f"{frames}/{i:05d}.jpg"
            if not os.path.exists(path):
                open(path, "w").write("" if i == calls["empty"] else calls.get("tag", "A"))

    monkeypatch.setattr(factory.subprocess, "run", render)
    monkeypatch.setattr(compose, "mux", lambda f, w, s, out, fps: open(out, "w").write("".join(open(f"{f}/{n}").read() for n in sorted(os.listdir(f)))))
    monkeypatch.setattr(qa, "check_video", lambda *_: calls.get("bad", []))
    return calls


def test_interrupted_newer_render_never_leaks_into_an_older_version(studio, monkeypatch):
    ep = EPISODES[0]
    assert factory.build(ep, [], fake) == [] and studio["render"] == 1
    assert factory.build(ep, [], fake) == [] and studio["render"] == 1  # unchanged: nothing to do
    original = factory.render_key
    monkeypatch.setattr(factory, "render_key", lambda *a: "new")
    studio.update(limit=5, tag="B")
    with pytest.raises(KeyboardInterrupt):
        factory.build(ep, [], fake)
    monkeypatch.setattr(factory, "render_key", original)
    studio.update(limit=None, tag="A")
    assert factory.build(ep, [], fake) == []
    assert set(open(f"{factory.READY}/{ep['id']}.mp4").read()) == {"A"}


def test_empty_frame_is_reported_then_repaired(studio):
    studio["empty"] = 3
    assert "rendered" in factory.build(EPISODES[0], [], fake)[0]
    studio["empty"] = None
    assert factory.build(EPISODES[0], [], fake) == []


def test_failed_video_is_pulled_from_ready(studio):
    ep = EPISODES[0]
    factory.build(ep, [], fake)
    studio["bad"] = ["broken"]
    assert factory.build(ep, [], fake) == ["broken"]
    assert os.listdir(factory.READY) == []


def test_silent_narration_is_blocked_before_rendering(studio):
    bad = factory.build(EPISODES[0], [], lambda *_: np.full(24000, 1e-6))
    assert "no audible narration" in bad[0] and studio["render"] == 0


def test_episode_id_must_match_its_file(tmp_path, monkeypatch):
    monkeypatch.setattr(factory, "EPS", str(tmp_path))
    (tmp_path / "copy.json").write_text(json.dumps(EPISODES[0]))
    with pytest.raises(ValueError):
        factory.episodes()


@pytest.mark.parametrize("colour,ok", [("black", False), ("testsrc", True)])
def test_video_gate(tmp_path, colour, ok):
    import shutil, subprocess
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg not installed")
    src = "testsrc=s=1080x1920:r=24:d=13" if ok else "color=black:s=1080x1920:r=24:d=13"
    out = str(tmp_path / "v.mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", src, "-f", "lavfi", "-i", "sine=f=300:d=13",
                    "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "48000", "-preset", "ultrafast", "-pix_fmt", "yuv420p", out], check=True)
    bad = qa.check_video(out, {"duration": 13, "captions": []})
    assert (bad == []) is ok, bad
