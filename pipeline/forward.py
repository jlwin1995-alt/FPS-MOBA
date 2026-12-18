"""Nightly forward test of the agreement-score top 6 (spec in docs/forward-test.md; declared 2026-12-04, spec version 1, never edited once it has run).

  python -m pipeline.forward --freeze --slate 2026-12-05     # right after the slate is imported and the plays are frozen, before the first start
  python -m pipeline.forward --score  --slate 2026-12-05     # after the slate is settled (safe to repeat; pending legs fill in later)
  python -m pipeline.forward --tally                          # rebuild site/data/forward.json and print the running record

Per leg (the model's own side = side of the base P(over)), one point each:
  A  the round-differential (adjusted) model is on the same side
  B  the base model's lean is 15 points or more
  C  three or more registered rules flag the leg (H10 does not count)
  D  CS2 only: the player's own last-10 (pipeline.l10 history, series before the slate's date, at least 8 of them) has 70% or more on that side
The picks are the six best by (score, best rule-cell shrunk rate from slates BEFORE this one, lean). Two comparison sets are frozen with them: the six biggest
leans, and H18 (the registered top-12). Nothing here feeds a Log, a play or a rule.
"""
import argparse, glob, json, math, os, sys
from collections import defaultdict
from datetime import datetime, timezone
from . import l10 as L10

LOG, PLAYS, FWD = "site/data/log", "data/plays", "data/forward"
SPEC = "1.2"
SKIP_RULES = {"all_under"}


def slates(log=LOG):
    return sorted(os.path.basename(f)[:-5] for f in glob.glob(f"{log}/20*.json"))


def load(s, log=LOG, plays=PLAYS):
    D = json.load(open(f"{log}/{s}.json"))
    P = json.load(open(f"{plays}/{s}.json"))
    return D["fps"] + D.get("moba", []), P


def rules_of(P):
    return {**P["rules"], **P.get("moba_rules", {})}


def cells_before(s, log=LOG, plays=PLAYS):
    """{(rule, side, prop): [hits, n]} from settled legs of slates sorted BEFORE s"""
    c = defaultdict(lambda: [0, 0])
    for t in slates(log):
        if t >= s:
            break
        try:
            L, P = load(t, log, plays)
        except (OSError, KeyError):
            continue
        res = {(x["Match"], x["Player"], x["Market"], x["Line"]): x.get("Result") for x in L}
        for r, v in rules_of(P).items():
            if r in SKIP_RULES:
                continue
            for l in v["legs"]:
                rr = res.get((l["match"], l["player"], l["market"], l["line"]))
                if rr in ("OVER", "UNDER"):
                    k = (r, l["side"], "HS" if "HS" in l["market"] else "Kills")
                    c[k][1] += 1
                    c[k][0] += rr == l["side"]
    return c


def candidates(s, hist, log=LOG, plays=PLAYS, skip_matches=()):
    L, P = load(s, log, plays)
    cells = cells_before(s, log, plays)
    flag = defaultdict(dict)
    for r, v in rules_of(P).items():
        if r in SKIP_RULES:
            continue
        for l in v["legs"]:
            flag[(l["match"], l["player"], l["market"], l["line"])][r] = l["side"]
    day = s[:10]
    out = []
    for x in L:
        po = x.get("P(over)")
        if po is None or "[NO MARKET]" in x["Match"] or x["Match"] in skip_matches:
            continue                                         # no PrizePicks line to play, or the match had already started when this was frozen
        pa = x.get("P(over) adj")
        pa = po if pa is None else pa
        side = "OVER" if po >= .5 else "UNDER"
        lean = abs(po - .5) * 100
        rs = flag.get((x["Match"], x["Player"], x["Market"], x["Line"]), {})
        A = int((pa >= .5) == (po >= .5))
        B = int(lean >= 15)
        C = int(len(rs) >= 3)
        D = 0
        if x["Match"].startswith("CS2"):
            ser = L10.lookup(hist, x["Player"])
            vals = [v[x["Market"]] for st, v in (ser or []) if st < day and x["Market"] in v][-10:]
            if len(vals) >= 8:
                n = len(vals)
                hit = sum(v > x["Line"] for v in vals) if side == "OVER" else sum(v < x["Line"] for v in vals)
                D = int(hit >= 0.7 * n)
        prop = "HS" if "HS" in x["Market"] else "Kills"
        best = 0.0
        for r, sd in rs.items():
            h, n = cells.get((r, sd, prop), (0, 0))
            best = max(best, (h + 10) / (n + 20))
        out.append(dict(match=x["Match"], player=x["Player"], market=x["Market"], line=x["Line"], side=side, p_over=po, p_adj=pa, lean=round(lean, 1),
                        rules=sorted(rs), A=A, B=B, C=C, D=D, score=A + B + C + D, cell=round(best, 4)))
    return out, P


def one_per_player(ranked, n=6):
    """A slip takes one leg per player: walk the ranking and keep a player's best-ranked leg only."""
    seen, out = set(), []
    for c in ranked:
        if c["player"] in seen:
            continue
        seen.add(c["player"])
        out.append(c)
        if len(out) == n:
            break
    return out


V3_FROM = "2026-12-09"          # the one-leg-per-match 5-pick variant (docs/forward-test-1pm.md) is frozen from this slate on; today's and earlier files are never touched


V4_FROM = "2026-12-16"          # the confidence-ranked variant (docs/forward-test-conf.md, spec 4.0) is frozen from this slate on; earlier files are never touched
CONF_MIN = 15                   # lean = |P(over) - 0.5| * 100; only legs at or above this are eligible for spec 4.0


def conf_picks(cand, n=5):
    """spec 4.0: eligible legs have lean >= CONF_MIN, ranked by lean alone (rule flags, score and cell play no part), then the 3.0 spread (one leg per match first)"""
    el = [c for c in cand if c["lean"] >= CONF_MIN]
    return one_per_match(sorted(el, key=lambda c: (-c["lean"], c["player"])), n)


def one_per_match(ranked, n=5):
    """the variant slip: first pass keeps a leg only if neither its player nor its match is already on the slip; if that leaves the slip short, a second
    pass fills the open places with the best-ranked remaining legs (one per player, at most two per match). The final list is in ranking order."""
    seen_p, seen_m, out = set(), set(), []
    for c in ranked:
        if c["player"] in seen_p or c["match"] in seen_m:
            continue
        seen_p.add(c["player"]); seen_m.add(c["match"])
        out.append(c)
        if len(out) == n:
            return out
    per_m = {m: 1 for m in seen_m}
    for c in ranked:
        if len(out) == n:
            break
        if c["player"] in seen_p or per_m.get(c["match"], 0) >= 2:
            continue
        seen_p.add(c["player"]); per_m[c["match"]] = per_m.get(c["match"], 0) + 1
        out.append(c)
    order = {id(c): k for k, c in enumerate(ranked)}
    return sorted(out, key=lambda c: order[id(c)])


def key(c):
    return (c["match"], c["player"], c["market"], c["line"])


def freeze(s, hist=None, log=LOG, plays=PLAYS, fwd=FWD, now=None, dry=False):
    path = f"{fwd}/{s}.json"
    if os.path.exists(path):
        raise SystemExit(f"forward: {path} is already frozen; it is never rewritten")
    hist = hist if hist is not None else L10.load_history()
    now = now or datetime.now(timezone.utc)
    try:                                                    # matches already started when this is frozen (read from the live board, so freeze right after the import)
        from .plays import late_matches
        late = sorted(m["match"] for m in late_matches(s, now.isoformat()))
    except (OSError, KeyError, ValueError):
        late = []
    cand, P = candidates(s, hist, log, plays, skip_matches=set(late))
    picks = one_per_player(sorted(cand, key=lambda c: (-c["score"], -c["cell"], -c["lean"])))
    lean6 = one_per_player(sorted(cand, key=lambda c: -c["lean"]))
    h18 = [dict(match=l["match"], player=l["player"], market=l["market"], line=l["line"], side=l["side"]) for l in P["rules"].get("top12", {}).get("legs", [])
           if "[NO MARKET]" not in l["match"] and l["match"] not in late]
    counted = (not dry) and bool(picks)                     # --dry: a trial, never counted; a night with no pick (every match had already started) has nothing to count
    rec = dict(slate=s, spec=SPEC, frozen_utc=now.isoformat(timespec="seconds"), counted=counted, late_matches=late,
               picks=picks, lean6=lean6, h18=h18, all_legs=len(cand))
    if s >= V3_FROM:                                        # the one-per-match variant uses the same ranking as the 6-pick picks
        rec["variant_1pm"] = one_per_match(sorted(cand, key=lambda c: (-c["score"], -c["cell"], -c["lean"])))
    if s >= V4_FROM:
        rec["variant_conf"] = conf_picks(cand)
    os.makedirs(fwd, exist_ok=True)
    json.dump(rec, open(path, "w"), indent=1)
    return rec


def outcome(res, side):
    return None if res not in ("OVER", "UNDER", "PUSH", "VOID") else ("push" if res in ("PUSH", "VOID") else int(res == side))   # a VOID leg (never played) shrinks the slip exactly like a push (amendment 2.1)


def score(s, log=LOG, plays=PLAYS, fwd=FWD):
    path = f"{fwd}/{s}.json"
    rec = json.load(open(path))
    L, _ = load(s, log, plays)
    res = {(x["Match"], x["Player"], x["Market"], x["Line"]): x.get("Result") for x in L}
    def mark(rows):
        return [dict(key=list(key(c)), side=c["side"], result=res.get(key(c)), outcome=outcome(res.get(key(c)), c["side"])) for c in rows]
    all_hits = [outcome(x.get("Result"), "OVER" if x["P(over)"] >= .5 else "UNDER") for x in L if x.get("P(over)") is not None]
    g = [h for h in all_hits if h in (0, 1)]
    rec["results"] = dict(picks=mark(rec["picks"]), lean6=mark(rec["lean6"]), h18=mark(rec["h18"]), all_legs=dict(hits=sum(g), n=len(g)))
    if "variant_1pm" in rec:
        rec["results"]["variant_1pm"] = mark(rec["variant_1pm"])
    if "variant_conf" in rec:
        rec["results"]["variant_conf"] = mark(rec["variant_conf"])
    json.dump(rec, open(path, "w"), indent=1)
    return rec


def wilson(h, n, z=1.96):
    if not n:
        return None
    p = h / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - w, 3), round(c + w, 3)]


V2_FROM = "2026-12-07"          # the 5-pick version (docs/forward-test-5pick.md) counts nights frozen and still unscored when it was declared: this one and later


def slip(outcomes, k, pay):
    """first k picks of a night -> (hits, graded, payout or None).
    Amendment 2.1 (2026-12-09): a push is a VOID. The slip shrinks to the legs that are left and pays on that smaller flex table (PAY[n]);
    a pending leg still leaves the payout open, and so does a size with no table."""
    o = outcomes[:k]
    g = [x for x in o if x in (0, 1)]
    h = sum(g)
    if any(x is None for x in o):
        return h, len(g), None
    n = len(g)                                               # legs left after the voids
    table = pay if n == k else PAY.get(n)
    return h, n, (table.get(h, 0) if table else None)


PAY = {5: {5: 10, 4: 2, 3: 0.4}, 6: {6: 25, 5: 2, 4: 0.4},
       4: {4: None, 3: 2}}        # size 4 exists only after a void; 3 of 4 = 2x is the user's stated payout (2026-12-09); 4 of 4 is not given, so that slip stays open (None)


def tally(fwd=FWD):
    rows = []
    agg = {k: [0, 0] for k in ("picks", "lean6", "h18", "all_legs")}
    agg5, pay5, pay6 = [0, 0], [], []
    pending = 0
    agg3, pay3, short3 = [0, 0], [], 0
    agg4, pay4, short4 = [0, 0], [], 0
    for f in sorted(glob.glob(f"{fwd}/20*.json")):
        r = json.load(open(f))
        if "results" not in r:
            continue
        counted = bool(r.get("counted", False))
        row = dict(slate=r["slate"], counted=counted, frozen_utc=r["frozen_utc"])
        for k in ("picks", "lean6", "h18"):
            g = [m["outcome"] for m in r["results"][k] if m["outcome"] in (0, 1)]
            row[k] = [sum(g), len(g)]
            pending += sum(m["outcome"] is None for m in r["results"][k])
            if counted:
                agg[k][0] += sum(g); agg[k][1] += len(g)
        oc = [m["outcome"] for m in r["results"]["picks"]]
        row["slip6"] = slip(oc, 6, PAY[6])
        row["slip5"] = slip(oc, 5, PAY[5])
        row["v2"] = counted and r["slate"] >= V2_FROM
        if row["v2"]:
            agg5[0] += row["slip5"][0]; agg5[1] += row["slip5"][1]
            if row["slip5"][2] is not None:
                pay5.append(row["slip5"][2])
        if counted and row["slip6"][2] is not None:
            pay6.append(row["slip6"][2])
        if counted and "variant_1pm" in r["results"]:
            o3 = [m["outcome"] for m in r["results"]["variant_1pm"]]
            g3 = [x for x in o3 if x in (0, 1)]
            agg3[0] += sum(g3); agg3[1] += len(g3)
            if len(o3) < 5:
                short3 += 1
            else:
                sl = slip(o3, 5, PAY[5])
                row["slip_1pm"] = sl
                if sl[2] is not None:
                    pay3.append(sl[2])
        if counted and "variant_conf" in r["results"]:
            o4 = [m["outcome"] for m in r["results"]["variant_conf"]]
            g4 = [x for x in o4 if x in (0, 1)]
            agg4[0] += sum(g4); agg4[1] += len(g4)
            if len(o4) < 5:
                short4 += 1
            else:
                sl = slip(o4, 5, PAY[5])
                row["slip_conf"] = sl
                if sl[2] is not None:
                    pay4.append(sl[2])
        a = r["results"]["all_legs"]
        row["all_legs"] = [a["hits"], a["n"]]
        if counted:
            agg["all_legs"][0] += a["hits"]; agg["all_legs"][1] += a["n"]
        rows.append(row)
    out = dict(spec=SPEC, breakeven=0.5425, pending=pending, slates=rows,
               total={k: dict(hits=v[0], n=v[1], rate=(round(v[0] / v[1], 3) if v[1] else None), ci95=wilson(*v)) for k, v in agg.items()},
               v2_five_pick=dict(from_slate=V2_FROM, hits=agg5[0], n=agg5[1], rate=(round(agg5[0] / agg5[1], 3) if agg5[1] else None), ci95=wilson(*agg5),
                                 slips=len(pay5), mean_payout=(round(sum(pay5) / len(pay5), 3) if pay5 else None)),
               variant_1pm=dict(from_slate=V3_FROM, hits=agg3[0], n=agg3[1], rate=(round(agg3[0] / agg3[1], 3) if agg3[1] else None), ci95=wilson(*agg3),
                                slips=len(pay3), short_nights=short3, mean_payout=(round(sum(pay3) / len(pay3), 3) if pay3 else None)),
               variant_conf=dict(from_slate=V4_FROM, hits=agg4[0], n=agg4[1], rate=(round(agg4[0] / agg4[1], 3) if agg4[1] else None), ci95=wilson(*agg4),
                                 slips=len(pay4), short_nights=short4, mean_payout=(round(sum(pay4) / len(pay4), 3) if pay4 else None)),
               six_pick_slips=dict(slips=len(pay6), mean_payout=(round(sum(pay6) / len(pay6), 3) if pay6 else None)))
    os.makedirs("site/data", exist_ok=True)
    json.dump(out, open("site/data/forward.json", "w"), indent=1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slate")
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--tally", action="store_true")
    ap.add_argument("--dry", action="store_true", help="freeze as a dry run (not counted), e.g. a slate frozen after some of its matches began")
    a = ap.parse_args()
    if a.freeze:
        r = freeze(a.slate, dry=a.dry)
        print(f"forward: {a.slate} frozen at {r['frozen_utc']}; " + ("COUNTED" if r["counted"] else "DRY RUN, not counted"))
        for c in r.get("variant_conf", []):
            print(f"  conf {c['lean']:4} {c['match'][6:]:14}|{c['player']:11}|{c['market'].replace('Maps 1-2 ', 'M12 '):9}|{c['line']:5}|{c['side'][0]}")
        for c in r.get("variant_1pm", []):
            print(f"  1pm {c['score']} {c['match'][6:]:14}|{c['player']:11}|{c['market'].replace('Maps 1-2 ', 'M12 '):9}|{c['line']:5}|{c['side'][0]}")
        for c in r["picks"]:
            print(f"  {c['score']} {c['match'][6:]:14}|{c['player']:11}|{c['market'].replace('Maps 1-2 ', 'M12 '):9}|{c['line']:5}|{c['side'][0]}|{c['p_over']*100:.0f}/{c['p_adj']*100:.0f}|{','.join(c['rules'])}")
    if a.score:
        r = score(a.slate)
        print(f"forward: {a.slate} scored: " + " ".join(f"{m['outcome']}" for m in r["results"]["picks"]))
    if a.tally or a.score:
        t = tally()
        for k, v in t["total"].items():
            print(f"  {k:9} {v['hits']}/{v['n']}" + (f" {100*v['rate']:.1f}% CI {v['ci95']}" if v["n"] else ""))
        print(f"  pending pick legs: {t['pending']}")
        v = t["v2_five_pick"]
        print(f"  5-pick version (from {v['from_slate']}): {v['hits']}/{v['n']}, {v['slips']} full slips, mean payout {v['mean_payout']}; 6-pick slips so far {t['six_pick_slips']['slips']}, mean payout {t['six_pick_slips']['mean_payout']}")
    if not (a.freeze or a.score or a.tally):
        ap.error("give --freeze, --score or --tally")


if __name__ == "__main__":
    sys.exit(main())
