"""Snapshot PrizePicks' board and check the frozen lines against it.

  python -m pipeline.ppboard --snapshot --slate 2026-12-01       # fetch CS2/VAL/LOL/DOTA now -> data/raw/prizepicks/<slate>/<UTC stamp>.json (parsed) and <UTC stamp>.raw.json (the feed as returned)
  python -m pipeline.ppboard --compare  --slate 2026-12-01       # latest snapshot vs the frozen Log lines -> data/raw/prizepicks/<slate>/moves.json
  python -m pipeline.ppboard --snapshot --compare --slate ...    # both; --feed-file F.json --title CS2 reads a saved board instead of the network

Read-only with respect to the model: nothing here changes a frozen Log, a play or a rule. A failure (blocked, timeout, changed shape) prints one line and writes nothing.
"""
import argparse, glob, json, os, re, sys
from datetime import datetime, timezone
from .names import norm, same_player
from .sources import prizepicks as PP

RAW = "data/raw/prizepicks"
LOG = "site/data/log"


def snapshot(slate, feed_file=None, title=None, raw=RAW, now=None):
    now = now or datetime.now(timezone.utc)
    legs, skipped, got, raws = [], {}, {}, {}
    if feed_file:
        raws[title or "CS2"] = json.load(open(feed_file))
        l, s = PP.parse(raws[title or "CS2"], title or "CS2")
        legs, skipped, got = l, s, {title or "CS2": len(l)}
    else:
        for t in PP.LEAGUES:
            try:
                raws[t] = PP.raw_board(t)
                l, s = PP.parse(raws[t], t)
            except Exception as e:
                print(f"ppboard: {t} board unavailable ({type(e).__name__}: {e}); skipped")
                continue
            legs += l
            got[t] = len(l)
            for k, v in s.items():
                skipped[k] = skipped.get(k, 0) + v
    if not legs:
        print("ppboard: no lines fetched, nothing written")
        return None
    path = f"{raw}/{slate}/{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(dict(schema=1, slate=slate, captured_utc=now.isoformat(timespec="seconds"), counts=got, skipped=skipped, legs=legs), open(path, "w"))
    # the unfiltered feed, as returned (every stat type, alternates, combos): for anyone who needs markets the parser skips
    json.dump(dict(schema=1, slate=slate, captured_utc=now.isoformat(timespec="seconds"), source=PP.BASE + "/projections", leagues=raws), open(path[:-5] + ".raw.json", "w"))
    print(f"ppboard: {len(legs)} lines {got} -> {path}" + (f"; skipped {skipped}" if skipped else ""))
    return path


def compare(log_legs, snap):
    """frozen Log legs [{Match, Player, Market, Line}] vs a snapshot dict -> report dict.
    A leg is matched on player and market. If the board lists that player and market on more than one game, the leg is 'ambiguous' and not scored."""
    by = {}
    for b in snap["legs"]:
        by.setdefault((norm(b["player"]), b["market"]), []).append(b)
    rows, c = [], dict(same=0, moved=0, off_board=0, ambiguous=0)
    for x in log_legs:
        cands = by.get((norm(x["Player"]), x["Market"])) or [b for (n, m), bs in by.items() if m == x["Market"] and same_player(n, x["Player"]) for b in bs]
        if not cands:
            c["off_board"] += 1
            rows.append(dict(match=x["Match"], player=x["Player"], market=x["Market"], frozen=x["Line"], board=None, status="off board"))
            continue
        lines = sorted({b["line"] for b in cands})
        if len(cands) > 1 and len(lines) > 1:
            c["ambiguous"] += 1
            rows.append(dict(match=x["Match"], player=x["Player"], market=x["Market"], frozen=x["Line"], board=lines, status="ambiguous"))
            continue
        b = cands[0]
        st = "same" if b["line"] == float(x["Line"]) else "moved"
        c[st] += 1
        rows.append(dict(match=x["Match"], player=x["Player"], market=x["Market"], frozen=x["Line"], board=b["line"], status=st, start=b["start"]))
    return dict(captured_utc=snap["captured_utc"], counts=c, legs=rows)


def latest(slate, raw=RAW):
    fs = sorted(f for f in glob.glob(f"{raw}/{slate}/*.json") if re.fullmatch(r"\d{8}T\d{6}Z\.json", os.path.basename(f)))      # snapshots only, not moves.json, l10.json or the .raw.json copies
    return fs[-1] if fs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slate", required=True)
    ap.add_argument("--snapshot", action="store_true")
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--feed-file")
    ap.add_argument("--title")
    ap.add_argument("--raw", default=RAW)
    ap.add_argument("--log", default=LOG)
    a = ap.parse_args()
    if not (a.snapshot or a.compare):
        ap.error("give --snapshot and/or --compare")
    if a.snapshot:
        snapshot(a.slate, a.feed_file, a.title, a.raw)
    if a.compare:
        f = latest(a.slate, a.raw)
        if not f:
            print("ppboard: no snapshot for this slate, run --snapshot first")
            return 1
        if not os.path.exists(f"{a.log}/{a.slate}.json"):
            print(f"ppboard: no frozen Log for {a.slate} yet (import the slate first)")
            return 1
        D = json.load(open(f"{a.log}/{a.slate}.json"))
        r = compare(D["fps"] + D["moba"], json.load(open(f)))
        json.dump(r, open(f"{a.raw}/{a.slate}/moves.json", "w"), indent=1)
        c = r["counts"]
        print(f"ppboard: {len(D['fps']) + len(D['moba'])} frozen legs vs {r['captured_utc']}: {c['same']} same, {c['moved']} moved, {c['ambiguous']} ambiguous, {c['off_board']} off board")
        for x in r["legs"]:
            if x["status"] == "moved":
                print(f"  moved   {x['match'][6:]:16}|{x['player']:12}|{x['market']:15}| frozen {x['frozen']} -> board {x['board']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
