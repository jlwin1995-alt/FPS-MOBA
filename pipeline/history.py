"""Per-player, per-map kills and headshots from finished CS2 matches (bo3.gg), kept so a player's own last-10 can be built.

  python -m pipeline.history --from 2026-10-05 [--to 2026-12-01]     # backfill / top up; safe to stop and run again (it resumes)
  python -m pipeline.history --recent 3                              # the daily job: the last 3 days

One file per start date, `data/raw/history/cs2/<YYYY-MM-DD>.jsonl`, one line per match:
  {id, slug, start, ok, maps:[{n, map, rounds, ok, players:[{name, alias, team, kills, hs, fk, fd}]}]}   (fk, fd: first kills and first deaths)
`ok` on a map is bo3's own identity check (10 players 5 v 5, kills vs deaths, hs <= kills, rounds add up) from pipeline.sources.bo3; a map with no player rows
(lower-tier events) is kept with `ok` false and no players so it is not fetched again. Matches that started within the last 3 days are re-fetched, because stats can
arrive late. Nothing here touches a frozen Log, a play or a rule.
"""
import argparse, json, os, sys
from datetime import datetime, timedelta, timezone
from .sources import bo3

DIR = "data/raw/history/cs2"


def compact(m, r):
    maps = []
    for g, ck in zip(r["maps"], r["checks"]):
        ok = bool(g["players"]) and ck["players_ok"] and ck["kills_vs_deaths_ok"] and ck["hs_le_kills"] and ck["rounds_ok"]
        maps.append(dict(n=g["n"], map=g["map"], rounds=g["rounds"], ok=bool(ok),
                         players=[dict(name=p["name"], alias=p["alias"], team=p["team"], kills=p["kills"], hs=p["hs"], fk=p.get("fk"), fd=p.get("fd")) for p in g["players"]]))
    return dict(id=m["id"], slug=m["slug"], start=m["start_date"], ok=bool(maps) and all(x["ok"] for x in maps) and not r["route2"]["mismatched"], maps=maps)


def load_day(day, d=DIR):
    p = f"{d}/{day}.jsonl"
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


def save_day(day, recs, d=DIR):
    os.makedirs(d, exist_ok=True)
    with open(f"{d}/{day}.jsonl", "w") as f:
        for r in sorted(recs, key=lambda r: (r["start"], r["id"])):
            f.write(json.dumps(r, separators=(",", ":")) + "\n")


def run(since, until, d=DIR, now=None, fetch=lambda a, b: bo3.finished_matches(a, b, max_pages=80), maps=bo3.match_maps):
    now = now or datetime.now(timezone.utc)
    fresh = (now - timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%S")
    ms = sorted(fetch(since, until), key=lambda m: m["start_date"])
    have = {}
    for m in ms:
        day = m["start_date"][:10]
        if day not in have:
            have[day] = {r["id"]: r for r in load_day(day, d)}
    n = new = bad = 0
    for m in ms:
        day = m["start_date"][:10]
        old = have[day].get(m["id"])
        stale = bool(old) and old["ok"] and any("fk" not in p for g in old["maps"] for p in g["players"])      # stored before first kills were kept
        if old and (old["start"] < fresh or old["ok"]) and not stale:
            continue
        try:
            rec = compact(m, maps(m))
        except Exception as e:
            bad += 1
            print(f"history: {m['slug']} failed ({type(e).__name__}: {str(e)[:60]})")
            continue
        have[day][m["id"]] = rec
        new += 1
        n += 1
        if n % 25 == 0:
            for dd, recs in have.items():
                save_day(dd, list(recs.values()), d)
            print(f"history: {n} fetched, {new} new so far (at {m['start_date'][:16]})", flush=True)
    for dd, recs in have.items():
        save_day(dd, list(recs.values()), d)
    print(f"history: {len(ms)} finished matches in range, {new} fetched, {bad} failed")
    return new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="since")
    ap.add_argument("--to", dest="until")
    ap.add_argument("--recent", type=int)
    ap.add_argument("--dir", default=DIR)
    a = ap.parse_args()
    now = datetime.now(timezone.utc)
    if a.recent:
        since, until = (now - timedelta(days=a.recent)).strftime("%Y-%m-%dT%H:%M:%S"), (now + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S")
    elif a.since:
        since, until = a.since + "T00:00:00", (a.until or (now + timedelta(days=1)).strftime("%Y-%m-%d")) + "T00:00:00"
    else:
        ap.error("give --from or --recent")
    run(since, until, a.dir)


if __name__ == "__main__":
    sys.exit(main())
