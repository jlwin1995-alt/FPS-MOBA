"""PrizePicks' own public board (partner-api.prizepicks.com/projections, the JSON their website draws from; no key, no login, undocumented).
It lists pre-game lines only: a game's lines disappear at the start, so what is not snapshotted before play is gone.
A refusal (403/429) or a changed shape is reported and never worked around."""
import json, re
from datetime import datetime, timezone
from .http import fetch, Refused

BASE = "https://partner-api.prizepicks.com"
LEAGUES = {"CS2": 265, "VAL": 159, "LOL": 121, "DOTA": 174}        # league ids from /leagues (checked 2026-11-30)
_STAT = re.compile(r"^maps?\s+(\d)(?:\s*-\s*(\d))?\s+(kills|headshots|first\s*bloods?)$", re.I)


def market(stat_type):
    """'MAPS 1-2 Headshots' -> 'Maps 1-2 HS', 'MAP 1 Kills' -> 'Map 1 Kills', 'MAPS 1-2 First Bloods' -> 'Maps 1-2 FB'; None for any stat the model does not price."""
    m = _STAT.match((stat_type or "").strip())
    if not m:
        return None
    a, b, what = m.groups()
    span = f"Maps {a}-{b}" if b else f"Map {a}"
    w = what.lower()
    return f"{span} {'HS' if w == 'headshots' else 'Kills' if w == 'kills' else 'FB'}"


def opponent(desc):
    """The board's description names the OPPONENT, not the player's team: 'MIBR MAPS 1-2' on a Nemiga player means Nemiga v MIBR."""
    return re.sub(r"\s+maps?\s+\d.*$", "", desc or "", flags=re.I).strip() or None


def parse(d, title):
    """-> (legs, skipped). legs: standard, pre-game, single-player lines in our markets; skipped: {reason: count}."""
    inc = {(i["type"], i["id"]): i["attributes"] for i in d.get("included", [])}
    legs, skipped = [], {}
    for p in d.get("data", []):
        try:
            a, rel = p["attributes"], p["relationships"]
            if a.get("odds_type") != "standard":
                skipped["alternate line"] = skipped.get("alternate line", 0) + 1
                continue
            if a.get("status") != "pre_game" or a.get("is_live") or a.get("in_game"):
                skipped["not pre-game"] = skipped.get("not pre-game", 0) + 1
                continue
            mk = market(a.get("stat_type"))
            if mk is None:
                k = "stat " + str(a.get("stat_type"))
                skipped[k] = skipped.get(k, 0) + 1
                continue
            pl = inc.get(("new_player", rel["new_player"]["data"]["id"]))
            if not pl or pl.get("combo") or "/" in (pl.get("team") or ""):
                skipped["combo or no player"] = skipped.get("combo or no player", 0) + 1
                continue
            legs.append(dict(title=title, player=pl.get("display_name") or pl["name"], team=pl.get("team"), opp=opponent(a.get("description")), market=mk, line=float(a["line_score"]),
                             desc=a.get("description"), start=datetime.fromisoformat(a["start_time"]).astimezone(timezone.utc).isoformat(timespec="seconds"),
                             updated=a.get("updated_at") or ""))
        except (KeyError, TypeError, ValueError):
            skipped["bad shape"] = skipped.get("bad shape", 0) + 1
    return legs, skipped


def raw_board(title, league_id=None):
    """one league's board exactly as the feed returned it ({data, included, ...}). Raises Refused / URL errors; the caller decides what a failure means."""
    lid = league_id or LEAGUES[title]
    return json.loads(fetch(f"{BASE}/projections?league_id={lid}&per_page=10000&single_stat=true"))


def board(title, league_id=None):
    """one league's board -> (legs, skipped)."""
    return parse(raw_board(title, league_id), title)
