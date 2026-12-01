"""Our own last-10 from the CS2 history: for each PrizePicks CS2 line, how many of the player's last 10 series (before the line's start) went over it.

  python -m pipeline.l10 --slate 2026-12-01      # latest raw snapshot -> data/raw/prizepicks/<slate>/l10.json and a printed table

A series value is the sum over Maps 1-2 (or Map 1 alone) of kills, headshots or first kills, taken only from maps whose stats passed bo3's identity checks.
A series where a map is missing or not ok is skipped, never counted as zero. A player is looked up under his bo3 name and nickname (dev1ce is also "device").
This is a separate number from PickFinder's last-10 (different history, no opponent or recency adjustment); no registered rule uses it.
"""
import argparse, glob, json, os, sys
from collections import defaultdict
from .names import norm, handle_keys
from .sources import prizepicks as PP

HIST = "data/raw/history/cs2"
RAW = "data/raw/prizepicks"
FIELD = {"Kills": "kills", "HS": "hs", "FB": "fk"}


def load_history(d=HIST):
    """-> {handle: [(start_iso, {market: value})]} oldest first; every handle a player is known by points at the same list"""
    out = {}
    for f in sorted(glob.glob(f"{d}/*.jsonl")):
        for line in open(f):
            m = json.loads(line)
            by = defaultdict(dict)
            for g in m["maps"]:
                if not g["ok"]:
                    continue
                for p in g["players"]:
                    by[(p["name"] or p["alias"], p["alias"])][g["n"]] = p
            for (name, alias), maps in by.items():
                vals = {}
                for field, key in FIELD.items():
                    if 1 in maps and maps[1].get(key) is not None:
                        vals[f"Map 1 {field}"] = maps[1][key]
                        if 2 in maps and maps[2].get(key) is not None:
                            vals[f"Maps 1-2 {field}"] = maps[1][key] + maps[2][key]
                if not vals:
                    continue
                lst = out.setdefault(norm(name), [])
                if alias and norm(alias) != norm(name):
                    out.setdefault(norm(alias), lst)
                lst.append((m["start"], vals))
    for v in {id(v): v for v in out.values()}.values():
        v.sort(key=lambda x: x[0])
    return out


def lookup(hist, player):
    for k in handle_keys(player):
        if k in hist:
            return hist[k]
    return None


def l10(hist, leg, n=10):
    series = lookup(hist, leg["player"])
    if series is None:
        return dict(n=0, over=0, push=0, under=0, avg=None, last=[], note="no history")
    vals = [v[leg["market"]] for s, v in series if s < leg["start"] and leg["market"] in v][-n:]
    ln = leg["line"]
    return dict(n=len(vals), over=sum(x > ln for x in vals), push=sum(x == ln for x in vals), under=sum(x < ln for x in vals),
                avg=(round(sum(vals) / len(vals), 2) if vals else None), last=vals[::-1][:6])


def report(legs, hist):
    return [dict(player=l["player"], team=l["team"], opp=l.get("opp"), market=l["market"], line=l["line"], start=l["start"], **l10(hist, l)) for l in legs if l["title"] == "CS2"]


def latest_raw(slate, raw=RAW):
    fs = sorted(glob.glob(f"{raw}/{slate}/*.raw.json"))
    return fs[-1] if fs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slate", required=True)
    ap.add_argument("--raw", default=RAW)
    ap.add_argument("--hist", default=HIST)
    a = ap.parse_args()
    f = latest_raw(a.slate, a.raw)
    if not f:
        print("l10: no raw snapshot for this slate, run python -m pipeline.ppboard --snapshot first")
        return 1
    snap = json.load(open(f))
    legs = []
    for t, d in snap["leagues"].items():
        if d:
            legs += PP.parse(d, t)[0]
    rows = report(legs, load_history(a.hist))
    json.dump(dict(snapshot=os.path.basename(f), captured_utc=snap["captured_utc"], legs=rows), open(f"{a.raw}/{a.slate}/l10.json", "w"), indent=1)
    miss = sorted({r["player"] for r in rows if r["n"] == 0})
    print(f"l10: {len(rows)} CS2 lines; {sum(r['n'] >= 10 for r in rows)} with 10 prior series, {sum(5 <= r['n'] < 10 for r in rows)} with 5-9, {sum(0 < r['n'] < 5 for r in rows)} with 1-4, {len(miss)} players with none {miss}")
    for r in sorted(rows, key=lambda r: (r["team"] or "", r["player"], r["market"])):
        print(f"{(r['team'] or '')[:13]:13}|{r['player']:10}|{r['market']:15}|{r['line']:5}|n{r['n']:2} o{r['over']} p{r['push']} u{r['under']} avg {r['avg']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
