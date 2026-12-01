# Reading PrizePicks' board from a workbook build

PrizePicks serves its own board as public JSON. **No key, no login, no cookie.** It is undocumented, so it can change or block without notice. Reference implementation: `pipeline/sources/prizepicks.py` (parser) and `pipeline/ppboard.py` (snapshot and check).

## Requests (plain HTTPS GET, any client)

| Need | URL |
|---|---|
| League ids | `https://partner-api.prizepicks.com/leagues` |
| One league's board | `https://partner-api.prizepicks.com/projections?league_id=<id>&per_page=10000&single_stat=true` |

League ids (checked 2026-11-30): **CS2 265, VAL 159, LoL 121, Dota2 174** (NBA 7, WNBA 3). Send an ordinary `User-Agent` header and one request per league; do not loop or hammer it.

## Reading the JSON (JSON:API shape)

`data[]` is the list of lines. Each item has `attributes` and `relationships.new_player.data.id`. `included[]` holds the players: match an item with `type == "new_player"` and the same `id`.

| Field | Where | Meaning |
|---|---|---|
| `line_score` | `attributes` | the line (a number) |
| `stat_type` | `attributes` | the market, e.g. `MAPS 1-2 Kills`, `MAPS 1-2 Headshots` (also `MAPS 1-2 First Bloods`, `MAPS 1-2 AWP Kills`, `MAPS 1-2 Kills (Combo)` on CS2) |
| `odds_type` | `attributes` | **keep `standard` only**; `goblin` and `demon` are different (alternate) bets |
| `status` | `attributes` | keep `pre_game` only; also skip `is_live` or `in_game` true |
| `start_time` | `attributes` | ISO 8601 with an offset (`2026-12-01T01:00:00.000-05:00`); convert to UTC |
| `description` | `attributes` | e.g. `MIBR MAPS 1-2`. **This names the OPPONENT**, not the player's team |
| `updated_at` | `attributes` | when the line last moved; if the same player and market appears twice, keep the newest |
| `display_name`, `name`, `team`, `combo` | `included` player `attributes` | player name as shown, team as shown, `combo` true for two-player lines (skip them) |

Our market names: `MAPS 1-2 Kills` -> `Maps 1-2 Kills`, `MAPS 1-2 Headshots` -> `Maps 1-2 HS`; the same pattern for `MAP 1` and `MAPS 1-3` when they are posted. Anything else is skipped.

## Rules that matter

* **Pre-game only.** A game's lines vanish when it starts; nothing is live. Pull before play and keep what you pulled (snapshot), because the same call after the start returns nothing for that game.
* **Lines move.** Pull again shortly before the first start and use the later one; `updated_at` shows when it last changed.
* **Join by player and market, then check the team.** A player can be on two games in a day (different lines); the board's `team` is the player's team and the opponent is in `description`.
* **Never route around a block.** A 403/429, a challenge page or a changed shape means stop and report. Do not retry in a loop, rotate headers or use another route.
* **The feed has no hit rates.** PickFinder's last-5/10/15 and the other apps' lines are not in it.

## Minimal Python

```python
import json, re, urllib.request
from datetime import datetime, timezone
def board(league_id):
    req = urllib.request.Request(f"https://partner-api.prizepicks.com/projections?league_id={league_id}&per_page=10000&single_stat=true",
                                 headers={"User-Agent": "workbook-builder/1.0"})
    d = json.load(urllib.request.urlopen(req, timeout=60))
    players = {(i["type"], i["id"]): i["attributes"] for i in d["included"]}
    out = []
    for p in d["data"]:
        a = p["attributes"]
        if a["odds_type"] != "standard" or a["status"] != "pre_game" or a.get("is_live") or a.get("in_game"): continue
        pl = players[("new_player", p["relationships"]["new_player"]["data"]["id"])]
        if pl.get("combo") or "/" in (pl.get("team") or ""): continue
        out.append(dict(player=pl.get("display_name") or pl["name"], team=pl["team"], opp=re.sub(r"\s+maps?\s+\d.*$", "", a["description"], flags=re.I),
                        market=a["stat_type"], line=float(a["line_score"]),
                        start_utc=datetime.fromisoformat(a["start_time"]).astimezone(timezone.utc).isoformat()))
    return out
```

Or run the repo's own snapshot, which does all of this and writes `data/raw/prizepicks/<slate>/<UTC stamp>.json`:
`python -m pipeline.ppboard --snapshot --slate <date>` (see docs/runbook.md for the line-move check against the frozen Log).
