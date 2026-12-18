"""Apply data/results/<slate>.json to the slate's frozen Log.

    python -m pipeline.settle --slate 2026-10-16

Only the settlement columns are written (Actual, Result, Source, Note). The frozen projection columns are never touched, an Actual already
on a row is never overwritten (a disagreement is reported instead), and legs the pull could not settle keep their reason in Note.
"""
import argparse, json

SRC = {"CS2": "bo3.gg", "VAL": "vlr.gg", "LOL": "gol.gg", "DOTA": "opendota"}


def apply(log, legs, title_of):
    """log: list of Log rows (dicts). legs: results legs. Returns (set, kept, conflicts, noted)."""
    idx = {(r.get("Match"), r.get("Player"), r.get("Market")): r for r in log}
    n = dict(set=0, same=0, conflict=[], noted=0, missing=0)
    for l in legs:
        r = idx.get((l["match"], l["player"], l["market"]))
        if r is None:
            n["missing"] += 1
            continue
        src = l.get("source") or SRC.get(title_of(l["match"]), "")
        if l["status"] == "ok":
            line = r.get("Line")
            res = "PUSH" if l["actual"] == line else ("OVER" if l["actual"] > line else "UNDER")
            cur = r.get("Actual")
            if isinstance(cur, (int, float)) and not isinstance(cur, bool):
                if cur == l["actual"]:
                    n["same"] += 1
                else:
                    n["conflict"].append((l["match"], l["player"], l["market"], cur, l["actual"]))
                continue
            r["Actual"], r["Result"], r["Source"], r["Note"] = l["actual"], res, src, None
            n["set"] += 1
        else:
            if r.get("Actual") is None:
                r["Note"] = l["status"] + (f" ({l['detail']})" if l.get("detail") else "")
                r["Source"] = src or None
                n["noted"] += 1
    return n


def override(log, items, now=None):
    """Deliberate, audited replacement of an Actual that is already settled. items: [{match, player, market, actual, source, reason}].
    Only the settlement columns change (Actual, Result, Source, Note); the old value is kept in Note and in the audit file the caller writes."""
    idx = {(r.get("Match"), r.get("Player"), r.get("Market")): r for r in log}
    done = []
    for it in items:
        r = idx.get((it["match"], it["player"], it["market"]))
        if r is None or r.get("Actual") is None:
            continue
        old, oldsrc, line = r["Actual"], r.get("Source"), r.get("Line")
        new = it["actual"]
        r["Actual"] = new
        r["Result"] = "PUSH" if new == line else ("OVER" if new > line else "UNDER")
        r["Source"] = it["source"]
        r["Note"] = f"overridden from {old} ({oldsrc}) to {new} ({it['source']}): {it['reason']}"
        done.append(dict(it, was=old, line=line))
    return done


def fill(log, items):
    """Audited fill of legs this project could not settle itself (no stats at its source, a failed identity check) from the builder's settled file.
    Only rows with no Actual are touched; a settled row is never changed here (that is `override`). items: [{match, player, market, actual, source, reason}]."""
    idx = {(r.get("Match"), r.get("Player"), r.get("Market")): r for r in log}
    done = []
    for it in items:
        r = idx.get((it["match"], it["player"], it["market"]))
        if r is None or r.get("Actual") is not None:
            continue
        line, new = r.get("Line"), it["actual"]
        r["Actual"] = new
        r["Result"] = "PUSH" if new == line else ("OVER" if new > line else "UNDER")
        r["Source"] = it["source"]
        r["Note"] = f"filled from the builder's settled file: {it['reason']}"
        done.append(dict(it, line=line))
    return done


def void(log, items):
    """Audited void of legs the player or match never played (a forfeit, a did-not-play): Result becomes VOID, Actual stays empty, only rows with no Actual are touched.
    A void leg is dropped from every hit rate and its slip shrinks (forward amendment 2.1). items: [{match, player, market, source, reason}]."""
    idx = {(r.get("Match"), r.get("Player"), r.get("Market")): r for r in log}
    done = []
    for it in items:
        r = idx.get((it["match"], it["player"], it["market"]))
        if r is None or r.get("Actual") is not None:
            continue
        r["Result"] = "VOID"
        r["Source"] = it["source"]
        r["Note"] = f"void: {it['reason']}"
        done.append(dict(it, line=r.get("Line")))
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slate", required=True)
    ap.add_argument("--site", default="site")
    ap.add_argument("--results", default="data/results")
    ap.add_argument("--fill", help="JSON file of audited fills ([{match, player, market, actual, source, reason}]) applied only to legs that have no result yet")
    ap.add_argument("--override", help="JSON file of audited overrides ([{match, player, market, actual, source, reason}]) applied to already-settled legs")
    ap.add_argument("--void", help="JSON file of audited voids ([{match, player, market, source, reason}]): legs never played (forfeit, did not play); Result is set to VOID")
    a = ap.parse_args()
    if a.void:
        import os
        path = f"{a.site}/data/log/{a.slate}.json"
        log = json.load(open(path))
        items = json.load(open(a.void))
        done = void(log["fps"] + log["moba"], items)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(log, f, separators=(",", ":"), ensure_ascii=False)
            f.write("\n")
        os.makedirs(f"{a.results}/voids", exist_ok=True)
        vp = f"{a.results}/voids/{a.slate}.json"
        prev = json.load(open(vp)) if os.path.exists(vp) else []
        json.dump(prev + done, open(vp, "w"), indent=1, ensure_ascii=False)
        print(f"voids applied: {len(done)} of {len(items)} -> {vp}")
        return
    if a.fill:
        import os
        path = f"{a.site}/data/log/{a.slate}.json"
        log = json.load(open(path))
        done = fill(log["fps"] + log["moba"], json.load(open(a.fill)))
        with open(path, "w", encoding="utf-8") as f:
            json.dump(log, f, separators=(",", ":"), ensure_ascii=False)
            f.write("\n")
        os.makedirs(f"{a.results}/fills", exist_ok=True)
        fp = f"{a.results}/fills/{a.slate}.json"
        prev = json.load(open(fp)) if os.path.exists(fp) else []
        json.dump(prev + done, open(fp, "w"), indent=1, ensure_ascii=False)
        print(f"fills applied: {len(done)} of {len(json.load(open(a.fill)))} -> {fp}")
        return
    if a.override:
        import os
        path = f"{a.site}/data/log/{a.slate}.json"
        log = json.load(open(path))
        items = json.load(open(a.override))
        done = override(log["fps"] + log["moba"], items)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(log, f, separators=(",", ":"), ensure_ascii=False)
            f.write("\n")
        os.makedirs(f"{a.results}/overrides", exist_ok=True)
        ap_ = f"{a.results}/overrides/{a.slate}.json"
        prev = json.load(open(ap_)) if os.path.exists(ap_) else []
        json.dump(prev + done, open(ap_, "w"), indent=1)
        print(f"overrides applied: {len(done)} of {len(items)} -> {ap_}")
        for d in done:
            print("  ", d["match"], d["player"], d["market"], d["line"], "was", d["was"], "now", d["actual"])
        return
    res = json.load(open(f"{a.results}/{a.slate}.json"))
    path = f"{a.site}/data/log/{a.slate}.json"
    log = json.load(open(path))
    title_of = lambda m: m.split(" ")[0]
    fl = [l for l in res["legs"] if l["match"].split(" ")[0] in ("CS2", "VAL")]
    ml = [l for l in res["legs"] if l["match"].split(" ")[0] in ("LOL", "DOTA")]
    a1, a2 = apply(log["fps"], fl, title_of), apply(log["moba"], ml, title_of)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(log, f, separators=(",", ":"), ensure_ascii=False)
        f.write("\n")
    for tag, x in (("FPS", a1), ("MOBA", a2)):
        print(f"{tag}: set {x['set']}, already settled {x['same']}, noted {x['noted']}, no log row {x['missing']}, conflicts {len(x['conflict'])}")
        for c in x["conflict"]:
            print("   CONFLICT", c)


if __name__ == "__main__":
    main()
