"""The rules that turn results into decisions."""
import datetime as dt, os, sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studio"))
import factory, monitor

NICHES = lambda: [{"id": "n", "status": "active", "formats": ["x", "y"]}, {"id": "m", "status": "backup", "formats": ["x"]}]


def rows(niche="n", hold=80, **views):
    return [{"episode": f"{f}{i}", "niche": niche, "format": f, "video_id": f"{f}{i}", "published": f"2027-01-{i + 1:02d}",
             "views": v, "average_percent_viewed": hold} for f, vs in views.items() for i, v in enumerate(vs)]


def reply(*data):
    return {"columnHeaders": [{"name": n} for n in ("video", "day", "views", "averageViewPercentage")], "rows": [list(d) for d in data]}


def test_videos_are_judged_on_the_same_seven_days_and_never_early(capsys):
    r = lambda: rows(x=[""])  # published 1 January
    data = reply(["x0", "2027-01-01", 100, 80], ["x0", "2027-01-07", 300, 60], ["x0", "2027-01-08", 9999, 10], ["other", "2027-01-02", 5, 5])
    early, ready, missing = r(), r(), r()
    assert monitor.record(early, data, dt.date(2027, 1, 9)) == [] and early[0]["views"] == ""
    assert monitor.record(ready, data, dt.date(2027, 1, 10)) == ["x0"]
    assert ready[0]["views"] == 400 and ready[0]["average_percent_viewed"] == 65
    assert monitor.record(missing, reply(), dt.date(2027, 1, 20)) == [] and missing[0]["views"] == ""
    assert "CHECK x0" in capsys.readouterr().out  # missing data is not zero views


def test_no_decision_until_every_format_has_a_fair_trial():
    assert monitor.decide([], NICHES())["action"] == "test"
    d = monitor.decide(rows(x=[90_000] * 5, y=[50] * 2 + [""]), NICHES())
    assert d["action"] == "test" and "y needs 1 more" in d["why"]


def test_winner_is_scaled_and_one_lucky_video_does_not_decide():
    d = monitor.decide(rows(x=[20_000, 15_000, 12_000], y=[900_000, 50, 60]), NICHES())
    assert d["action"] == "scale" and d["formats"] == ["x", "x", "y"] and "y0" in d["why"]


def test_flop_switches_to_a_backup_or_scouts_when_none_is_left():
    flop = rows(x=[900] * 3, y=[50] * 3)
    assert monitor.decide(flop, NICHES())["to"] == "m"
    assert monitor.decide(flop, NICHES()[:1])["action"] == "scout"
    assert factory.plan([], flop, NICHES(), [])[1] == []


def test_fading_niche_brings_in_the_next_one():
    fade = rows(x=[50_000] * 6 + [2_000] * 6, y=[]) + rows(y=[1] * 3)
    for i, r in enumerate(fade[12:]):
        r["published"] = f"2026-12-0{i + 1}"
    assert monitor.decide(fade, NICHES())["action"] == "refresh"
    assert monitor.decide(fade[:9] + fade[12:], NICHES())["action"] == "scale"
    better = monitor.decide(fade + rows(niche="m", x=[30_000] * 3), NICHES())
    assert better["action"] == "switch" and better["to"] == "m"


def test_weak_openings_are_flagged():
    assert "leave early" in monitor.decide(rows(x=[5] * 3, hold=55), NICHES())["notes"][0]
    assert monitor.decide(rows(x=[5] * 3, hold=75), NICHES())["notes"] == []


def test_plan_balances_the_trial_and_asks_for_missing_ideas():
    ideas = [{"id": i, "format": f, "niche": "n", "title": i, "buyers": "", "buyer_value": 1} for i, f in (("a", "x"), ("b", "x"), ("c", "y"))]
    eps = [{"id": "old", "format": "x", "niche": "n"}]
    assert [p.get("id") for p in factory.plan(ideas, [], NICHES(), eps)[1]] == ["c", "a", None]
    assert [p.get("id") for p in factory.plan([dict(i, niche="m") for i in ideas], [], NICHES(), eps)[1]] == [None] * 3


def test_a_niche_needs_two_strong_new_channels_not_one_hit():
    ch = lambda t, videos, views, top, created="2026-11-01": dict(niche="a", title=t, id=t, videos=videos, views=views, top=top, created=created)
    today = dt.date(2026, 12, 30)
    good, hit, old = ch("good", 40, 8_000_000, 500_000), ch("hit", 10, 9_000_000, 8_900_000), ch("old", 90, 50_000_000, 1_000_000, "2020-01-01")
    assert not monitor.judge_niches([good, hit, old], today)["a"]["passes"]
    assert monitor.judge_niches([good, dict(good, id="g2")], today)["a"]["passes"]


def test_switching_retires_the_old_niche():
    n = NICHES()
    monitor.activate(n, "m")
    assert [x["status"] for x in n] == ["retired", "active"]
    with pytest.raises(ValueError):
        monitor.activate(n, "n")


def test_credit_cap_cannot_be_passed(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(monitor, "HERE", str(tmp_path))
    assert monitor.main(["budget", "45", "scout"]) == 0
    assert monitor.main(["budget", "10", "more"]) == 1
    assert "5 of 50" in (monitor.main(["budget"]), capsys.readouterr().out)[1]


def test_shipped_files_agree():
    niches = monitor.load("niches.json", [])
    assert sum(n["status"] == "active" for n in niches) == 1
    ids = {n["id"] for n in niches}
    for r in monitor.read_csv("metrics.csv"):
        assert r["niche"] in ids and r["episode"] in {e["id"] for e in factory.episodes()}
