#!/usr/bin/env python3
"""Watches results, decides what to do next, and keeps the list of backup niches.

  monitor.py add <episode> <youtube_id> <YYYY-MM-DD>   start tracking a scheduled video
  monitor.py record <results.json>                     store a vidIQ channel_analytics reply (dimensions: video, day)
  monitor.py decide                                    what the results say to do next
  monitor.py scout <channels.json>                     judge niches from channel numbers, update the backups
  monitor.py activate <niche>                          make a backup the active niche
  monitor.py budget [credits "what for"]               credits left this month, or log a spend (refused over the cap)
"""
import csv, datetime as dt, json, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = ["episode", "niche", "format", "video_id", "published", "views", "average_percent_viewed", "leads"]
WINDOW, LAG = 7, 2  # judge every video on its first 7 days; YouTube's numbers arrive about 2 days late
TRIALS, HIT = 3, 10_000  # videos per format before comparing; 7-day views that count as a hit
STRONG_HOLD = 70  # average % viewed; below this the opening or pacing needs work
NEW_DAYS, NEW_VIDEOS, STRONG_VIEWS = 120, 30, 100_000  # what makes another channel evidence for a niche
MONTHLY_CREDITS = 50
median = statistics.median


def path(name):
    return os.path.join(HERE, name)


def load(name, default):
    if not os.path.exists(path(name)):
        return default
    with open(path(name)) as f:
        return json.load(f)


def save(name, data):
    with open(path(name) + ".part", "w") as f:
        json.dump(data, f, indent=1)
        f.write("\n")
    os.replace(path(name) + ".part", path(name))


def read_csv(name):
    if not os.path.exists(path(name)):
        return []
    with open(path(name), newline="") as f:
        return list(csv.DictReader(f))


def write_csv(name, fields, rows):
    with open(path(name) + ".part", "w", newline="") as f:
        w = csv.DictWriter(f, fields, restval="", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    os.replace(path(name) + ".part", path(name))


def active(niches):
    return next(n["id"] for n in niches if n["status"] == "active")


def judged(rows, niche=None):
    return [r for r in rows if r["views"] != "" and niche in (None, r["niche"])]


def record(rows, reply, today):
    """Fill in 7-day views. Videos still inside their window stay blank, so nothing is judged early."""
    cols = [c["name"] for c in reply["columnHeaders"]]
    data = [dict(zip(cols, r)) for r in reply["rows"]]
    done = []
    for r in rows:
        start = dt.date.fromisoformat(r["published"])
        if r["views"] != "" or today < start + dt.timedelta(WINDOW + LAG):
            continue
        days = [d for d in data if d["video"] == r["video_id"] and start <= dt.date.fromisoformat(d["day"]) < start + dt.timedelta(WINDOW)]
        if not days:  # no rows can mean zero views or a missing report, so leave it for a person to check
            print(f"CHECK {r['episode']}: no results returned for {r['video_id']}")
            continue
        views = sum(int(d["views"]) for d in days)
        r["views"] = views
        r["average_percent_viewed"] = round(sum(d["views"] * d["averageViewPercentage"] for d in days) / views, 1) if views else 0
        done.append(r["episode"])
    return done


def decide(rows, niches):
    """One action: test, scale, refresh, switch or scout. `formats` is the mix for the next three videos."""
    niche = active(niches)
    seen = judged(rows, niche)
    by = {}
    for r in seen:
        by.setdefault(r["format"], []).append(float(r["views"]))
    order = sorted(by, key=lambda k: -median(by[k]))
    out = {"niche": niche, "judged": len(seen), "medians": {k: median(by[k]) for k in order}, "notes": []}
    holds = [float(r["average_percent_viewed"]) for r in seen if r["average_percent_viewed"] != ""]
    if len(holds) >= TRIALS and median(holds) < STRONG_HOLD:
        out["notes"].append(f"Viewers leave early (median {median(holds):.0f}% watched). Shorten the opening and get to the reveal sooner.")
    formats = next(n["formats"] for n in niches if n["id"] == niche)
    if any(len(by.get(f, [])) < TRIALS for f in formats):
        short = {f: TRIALS - len(by.get(f, [])) for f in formats if len(by.get(f, [])) < TRIALS}
        return out | {"action": "test", "why": "Not enough results yet: " + ", ".join(f"{f} needs {n} more" for f, n in short.items())}
    backup = next((n["id"] for n in niches if n["status"] == "backup"), None)
    if max(map(max, by.values())) < HIT:
        why = f"All formats tested and no video reached {HIT:,} views."
        return out | ({"action": "switch", "to": backup, "why": why} if backup else {"action": "scout", "why": why})
    best = {"formats": [order[0], order[0], order[1] if len(order) > 1 else order[0]]}
    late = [float(r["views"]) for r in sorted(seen, key=lambda r: r["published"])][-2 * 2 * TRIALS:]
    old, new = late[:-2 * TRIALS], late[-2 * TRIALS:]
    for n in niches:  # a backup tested during a refresh takes over once it does better
        trial = [float(r["views"]) for r in judged(rows, n["id"])] if n["status"] == "backup" else []
        if len(trial) >= TRIALS and median(trial) > median(new):
            return out | {"action": "switch", "to": n["id"], "why": f"{n['id']} is now beating {niche}."}
    if len(old) == len(new) and median(new) < median(old) / 2 and max(new) < HIT:
        return out | best | {"action": "refresh", "to": backup, "why": "Views have halved over the last six videos. Test the next niche in one of every three slots."}
    top = max(seen, key=lambda r: float(r["views"]))
    return out | best | {"action": "scale", "why": f"{order[0]} is the best format. Make a follow-up to {top['episode']}."}


def judge_niches(channels, today):
    """A niche passes when two or more independent channels, new or with few videos, do well even without their biggest hit."""
    out = {}
    for c in channels:
        n = out.setdefault(c["niche"], {"checked": 0, "strong": []})
        n["checked"] += 1
        age = (today - dt.date.fromisoformat(c["created"])).days
        rest = (c["views"] - c["top"]) / max(c["videos"] - 1, 1)
        if c["videos"] > 1 and (age <= NEW_DAYS or c["videos"] < NEW_VIDEOS) and rest >= STRONG_VIEWS:
            n["strong"].append({"title": c["title"], "id": c["id"], "videos": c["videos"], "average_without_top_hit": round(rest),
                                "videos_per_week": round(c["videos"] / max(age, 7) * 7, 1)})
    for n in out.values():
        n["strong"].sort(key=lambda s: -s["average_without_top_hit"])
        n["passes"] = len(n["strong"]) >= 2
        n["score"] = round(median(s["average_without_top_hit"] for s in n["strong"])) if n["strong"] else 0
    return dict(sorted(out.items(), key=lambda x: (-x[1]["passes"], -x[1]["score"])))


def activate(niches, name):
    if name not in [n["id"] for n in niches if n["status"] == "backup"]:
        raise ValueError(f"{name!r} is not a backup niche")
    for n in niches:
        n["status"] = {"active": "retired"}.get(n["status"], n["status"]) if n["id"] != name else "active"


def main(argv):
    today = dt.date.today()
    cmd, a = (argv or [""])[0], argv[1:]
    rows, niches = read_csv("metrics.csv"), load("niches.json", [])
    if cmd == "add" and len(a) == 3:
        with open(path(f"episodes/{a[0]}.json")) as f:
            ep = json.load(f)
        if any(r["episode"] == a[0] for r in rows):
            raise ValueError(f"{a[0]} is already tracked")
        dt.date.fromisoformat(a[2])
        rows.append(dict(episode=a[0], niche=ep.get("niche", active(niches)), format=ep["format"], video_id=a[1], published=a[2], views=""))
        write_csv("metrics.csv", FIELDS, rows)
    elif cmd == "record" and len(a) == 1:
        with open(a[0]) as f:
            print("Judged:", ", ".join(record(rows, json.load(f), today)) or "none ready yet")
        write_csv("metrics.csv", FIELDS, rows)
    elif cmd == "decide":
        print(json.dumps(decide(rows, niches), indent=1))
    elif cmd == "scout" and len(a) == 1:
        with open(a[0]) as f:
            found = judge_niches(json.load(f), today)
        for name, n in found.items():
            print(f"{'PASS' if n['passes'] else 'fail'}  {name}: {len(n['strong'])} strong of {n['checked']}, median {n['score']:,}")
            for s in n["strong"]:
                print(f"        {s['title']}: {s['average_without_top_hit']:,} average without top hit, {s['videos']} videos, {s['videos_per_week']} a week")
    elif cmd == "activate" and len(a) == 1:
        activate(niches, a[0])
        save("niches.json", niches)
    elif cmd == "budget":
        log = read_csv("credits.csv")
        left = MONTHLY_CREDITS - sum(int(r["credits"]) for r in log if r["date"][:7] == today.isoformat()[:7])
        if a:
            if int(a[0]) > left:
                print(f"REFUSED: {a[0]} credits is over the {left} left this month")
                return 1
            write_csv("credits.csv", ["date", "credits", "what"], log + [{"date": today.isoformat(), "credits": int(a[0]), "what": a[1]}])
            left -= int(a[0])
        print(f"{left} of {MONTHLY_CREDITS} credits left this month")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
