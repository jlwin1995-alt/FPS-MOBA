"""Score a SHADOW projection variant against the live (registered) model once its slate is settled:   python -m pipeline.shadow [--variant vetosim]
A shadow file (data/shadow/<variant>/<slate>.json) is a frozen copy of the projections a variant workbook produced before play (the commit time is the record).
It is NOT a rule and never feeds plays, the site or the evaluation. Per slate and pooled, on the graded legs, live vs shadow:
  Brier score of P(over) (lower is better), hit rate on the model's own side (P(over) >= 0.5 = over), and the legs where the two sides differ (who was right).
The map assignment each used is listed so the veto simulation can be checked against the maps actually played."""
import argparse, math, glob, json, os

LOG = "site/data/log"


def key(r):
    return (r["Match"], r["Player"], r["Market"], float(r["Line"]))


def score(rows):
    n = len(rows)
    if not n:
        return None
    br = sum((r["p"] - (r["res"] == "OVER")) ** 2 for r in rows) / n
    hit = sum((r["p"] >= .5) == (r["res"] == "OVER") for r in rows)
    return dict(n=n, brier=round(br, 4), hits=hit, rate=round(hit / n, 4))


def compare(variant="vetosim", shadow_dir="data/shadow", log_dir=LOG):
    out = {}
    for f in sorted(glob.glob(os.path.join(shadow_dir, variant, "20*.json"))):
        slate = os.path.basename(f)[:-5]
        sh = json.load(open(f))
        lp = os.path.join(log_dir, f"{slate}.json")
        if not os.path.exists(lp):
            continue
        live = {key(r): r for r in json.load(open(lp))["fps"]}
        L, S, D = [], [], []
        for r in sh["rows"]:
            o = live.get(key(r))
            if not o or o.get("Result") not in ("OVER", "UNDER") or r.get("P(over)") is None or o.get("P(over)") is None:
                continue
            L.append(dict(p=o["P(over)"], res=o["Result"])); S.append(dict(p=r["P(over)"], res=o["Result"]))
            if (o["P(over)"] >= .5) != (r["P(over)"] >= .5):
                D.append(dict(live=o["P(over)"], shadow=r["P(over)"], res=o["Result"]))
        out[slate] = dict(live=score(L), shadow=score(S), differ=len(D),
                          differ_live_right=sum((d["live"] >= .5) == (d["res"] == "OVER") for d in D),
                          differ_shadow_right=sum((d["shadow"] >= .5) == (d["res"] == "OVER") for d in D))
    return out


def freeze(variant, slate, xlsx, shadow_dir="data/shadow"):
    """extract a variant workbook's Log rows into data/shadow/<variant>/<slate>.json (commit it before the first match: the commit time is the record)"""
    from .import_xlsx import import_fps
    s, fps, _, log = import_fps(xlsx)
    if s != slate[:10]:
        raise SystemExit(f"the shadow workbook says {s}, not {slate}: nothing written")
    keep = ("Match", "Player", "Market", "Line", "Proj", "P(over)", "P(over) adj", "Maps used", "Rounds used")
    out = dict(slate=slate, variant=variant, registered=False, source=os.path.basename(xlsx), built=fps.get("built"),
               matches={m["id"]: dict(maps=[m.get("m1"), m.get("m2"), m.get("m3")], pick1=m.get("pick1"), picks_from=m.get("picks_from")) for m in fps["matches"]},
               rows=[{k: r.get(k) for k in keep} for r in log])
    path = os.path.join(shadow_dir, variant, f"{slate}.json")
    if os.path.exists(path):
        raise SystemExit(f"{path} already frozen: left as it is")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(out, open(path, "w"), indent=1)
    return path, len(out["rows"])


def switch_status(cmp, need=300, rate_bar=0.58):
    """pooled read against the pre-registered switch criterion (docs/shadow-switch-criterion.md): flipped legs on slates whose shadow was frozen before play"""
    def late(k):  # a shadow frozen after play began is a record, not a test (file carries late=true)
        try:
            return bool(json.load(open(f"data/shadow/vetosim/{k}.json")).get("late"))
        except OSError:
            return False
    r = {k: v for k, v in cmp.items() if v.get("live") and not late(k)}
    d = sum(v["differ"] for v in r.values())
    s = sum(v["differ_shadow_right"] for v in r.values())
    n = sum(v["live"]["n"] for v in r.values())
    w = lambda x: sum(v[x]["brier"] * v[x]["n"] for v in r.values()) / n if n else None
    ci = None
    if d:
        p = s / d; z = 1.96
        c = (p + z * z / (2 * d)) / (1 + z * z / d)
        h = z * math.sqrt(p * (1 - p) / d + z * z / (4 * d * d)) / (1 + z * z / d)
        ci = [round(c - h, 3), round(c + h, 3)]
    ok = bool(d >= need and ci and ci[0] > 0.5 and s / d >= rate_bar and w("shadow") < w("live"))
    return dict(slates=len(r), legs=n, flipped=d, shadow_right=s, rate=(round(s / d, 3) if d else None), wilson=ci,
                brier_live=(round(w("live"), 4) if n else None), brier_shadow=(round(w("shadow"), 4) if n else None),
                needed=need, rate_bar=rate_bar, criterion_met=ok)


def site_data(variant="vetosim", shadow_dir="data/shadow", log_dir=LOG):
    """the slim file the Shadow tab reads: every shadow leg next to the live frozen leg, with the result once settled, plus the comparison per slate"""
    cmp = compare(variant, shadow_dir, log_dir)
    slates = {}
    for f in sorted(glob.glob(os.path.join(shadow_dir, variant, "20*.json"))):
        slate = os.path.basename(f)[:-5]
        sh = json.load(open(f))
        lp = os.path.join(log_dir, f"{slate}.json")
        live = {key(r): r for r in json.load(open(lp))["fps"]} if os.path.exists(lp) else {}
        rows = []
        for r in sh["rows"]:
            o = live.get(key(r)) or {}
            rows.append(dict(match=r["Match"], player=r["Player"], market=r["Market"], line=r["Line"],
                             title=o.get("Title"), l10=o.get("PF L10"),
                             live_proj=o.get("Proj"), live_p=o.get("P(over)"), live_adj=o.get("P(over) adj"), live_maps=o.get("Maps used"),
                             sh_proj=r.get("Proj"), sh_p=r.get("P(over)"), sh_adj=r.get("P(over) adj"), sh_maps=r.get("Maps used"),
                             actual=o.get("Actual"), result=o.get("Result")))
        slates[slate] = dict(built=sh.get("built"), source=sh.get("source"), matches=sh.get("matches"), rows=rows, compare=cmp.get(slate))
    return dict(variant=variant, registered=False, slates=slates)


def S_freeze(a):
    if not a.slate:
        raise SystemExit("--freeze needs --slate")
    return freeze(a.variant, a.slate, a.freeze)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="vetosim")
    ap.add_argument("--site", default="site/data/shadow.json", help="slim file for the Shadow tab; '' to skip")
    ap.add_argument("--freeze", metavar="XLSX", help="freeze this variant workbook for --slate first")
    ap.add_argument("--slate")
    a = ap.parse_args()
    if a.freeze:
        print("frozen %s: %d rows" % S_freeze(a))
    if a.site:
        os.makedirs(os.path.dirname(a.site), exist_ok=True)
        json.dump(site_data(a.variant), open(a.site, "w"), separators=(",", ":"), ensure_ascii=False)
    rep = compare(a.variant)
    for s, t in rep.items():
        print(s, "live", t["live"], "| shadow", t["shadow"], f"| sides differ on {t['differ']}: live right {t['differ_live_right']}, shadow right {t['differ_shadow_right']}")
    if not rep:
        print("no settled slate with a shadow file yet")
    else:
        t = switch_status(rep)
        print(f"switch criterion: {t['flipped']}/{t['needed']} flipped legs, shadow right {t['shadow_right']} ({t['rate']}), Wilson {t['wilson']}, Brier live {t['brier_live']} / shadow {t['brier_shadow']}; met: {t['criterion_met']}")


if __name__ == "__main__":
    main()
