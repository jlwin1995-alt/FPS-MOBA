# Rules and model summary, for syncing the workbook builder with the site project

Written 2026-12-05 from the repo (`pipeline/evaluate.py`, `docs/*`, the site's Methodology page). Where the builder's own framework differs, the differences are listed at the end as questions, not decided here.

**Status in one line:** everything is PAPER. No rule has a confirmed edge. Flex breakeven used throughout is about **54.25%** per leg. Records below are forward records through the 2026-12-04 settle (the 12-04 slate is partly settled).

## 1. What the site project needs from each workbook

* **One FPS workbook (CS2 + Valorant) and one MOBA workbook (LoL + Dota 2) per slate**, plus, when available, the **veto-sim shadow** FPS workbook (same board, different map assumption; never feeds a play or the Scorecard).
* **`Config!SLATE_DATE` must equal the slate date** (`2026-12-03` for part A; a second upload the same day is imported as `2026-12-03b`, so the workbook's date stays `2026-12-03`).
* **The workbook must hold calculated values.** A file saved by a script has formulas and no results and is refused. `python -m pipeline.recalc` fixes it; the 12-04 and 12-05 FPS/MOBA files both arrived uncalculated.
* **`PROJ_MODE` stays 0** (KPR x rounds) unless we decide otherwise together; the kills-per-map version is logged as a shadow column, not published.
* **One row per (match, player, market).** Markets: `Map 1`, `Maps 1-2`, `Maps 1-3` Kills; `Map 1`, `Maps 1-2` HS (CS2 only; PickFinder posts no Valorant HS%). Match key is `<TITLE> . <A tag> vs <B tag>`.
* **What each Log row must carry:** Line, Proj, P(over), P(under), Proj adj, P(over) adj, Proj map-free, Proj KPM and P(over) KPM, PF L10 (PickFinder last-10 hit rate as a fraction), TP book median, Maps used, Rounds used.
* **Matches with no PrizePicks line** appear in the workbook as `[NO MARKET]`. They get projections but are not playable; the site excludes them from forward-test picks.
* **PickFinder under-enumerates.** PrizePicks lists matches and players PickFinder's board does not (12-04: Astralis v BetBoom and FURIA v 1win; 12-01: 1win's players; 12-02: 35 lines). Those cannot be registered without a projection row.

## 2. What the model computes (the workbook's Calc and Projections tabs, ported line for line in `site/fps.js` and `site/moba.js`)

* **CS2/Valorant kills:** per-map KPR (shrunk toward overall KPR by `SHRINK_MAPS`) x expected rounds on that map. Maps 1-2 = map 1 + map 2; Maps 1-3 adds P(map 3) x map 3. **HS** = kills x per-map HS% (CS2). **P(over)** = normal approximation, variance = `KILLS_DISPERSION` x projection, continuity-corrected, with P(push) shown separately for whole-number lines.
* **Maps** come from PickFinder's Map Picks (a likelihood, not the veto). **Rounds** from Thunderpick's Total Rounds ladder at its 50% crossing.
* **Round-differential layer ("adj")** for CS2: ~4.76 kills per round won, ~1.82 per round lost; adjusts a player's KPR for the round share he is expected to have tonight (HLTV conditional margins weighted by Thunderpick map-winner odds). `Proj adj` / `P(over) adj` are the columns the rules use as the "second model".
* **Kills-per-map shadow** (`Proj KPM`, `P(over) KPM`): career kills/map x maps that count; logged beside the published number (hypothesis H9).
* **MOBA:** players score ~2x kills in map wins vs losses (LoL median 2.2x, Dota 1.77x); kills = env x (P(win) x k_win + (1-P(win)) x k_loss), with a win/loss mixture in the spread.
* **Veto-sim shadow:** same board with maps from a veto simulation (builder's "HLTV veto sim"). Frozen before play, scored apart; it has traded wins with the base model (about even over 7 slates) and is not registered.

## 3. The registered play rules (declared before they were tested; test slates start after the "after" date)

"Both models" = base `P(over)` and round-differential `P(over) adj`. "Lean" = distance of P(over) from 50%, in points. A leg's side is the base model's side unless the rule fixes it.

| Id | Rule key | Definition | Declared / counts after | Forward record |
|---|---|---|---|---|
| H8 | `agree10` | both models on the same side, both lean >= 10 | 2026-10-17 / after 10-17 | 970/1800 (53.9%) |
| H10 | `all_under` | the under on every leg | after 10-19 | 2813/5680 (49.5%) |
| H11 | `under_core` | under where both models under, base P(over) < 40%, line outside 20-25, PF L10 in [0.3, 0.7), not a Maps 1-3 kills leg | after 10-21 | 458/871 (52.6%) |
| H12 | `l10_over` | over where PF L10 >= 0.8 | 2026-10-25 / after 10-24 | 215/397 (54.2%) |
| H13 | `agree20` | both models same side, both lean >= 20 | 2026-10-27 / after 10-26 | 128/246 (52.0%) |
| H14 | `moba_lean20` | MOBA legs, model's P(over) 20+ points from 50%, on the model's side | 2026-10-28 / after 10-27 | 10/25 (40.0%) |
| H15 | `hs_side` | every headshot leg, base model's side | 2026-10-31 / after 10-30 | 853/1714 (49.8%) |
| H16 | `l10_hs_over` | over on a HS leg where base P(over) >= 50% and PF L10 >= 0.8 | 2026-11-14 / after 11-13 | 48/76 (63.2%) |
| H17 | `lean25_l10_over` | over where base P(over) >= 75%, adj >= 50%, PF L10 >= 0.8 | 2026-11-15 / after 11-14 | 11/17 (64.7%) |
| H18 | `top12` | slate shortlist of at most 12 FPS legs (below) | 2026-11-18 / after 11-17 | 85/147 (57.8%) |

**H18 top-12:** eligible if the leg is on H8 or H16, every per-leg rule that selects it takes the same side, the adjusted model agrees, and base lean >= 15. Score = lean + 100 x sum over the leg's rules of (that rule's frozen forward cell rate - 50%); the cell rates (rule x side x Kills/HS) are frozen from the evaluation through 2026-11-17 and never updated. Greedy by score, at most 2 legs per match, 1 per player.

**H1-H7, H9** are model-quality hypotheses (rounds bias, map layer, gap predicts gap, hit rate rises with lean, projection beats the line, round-differential layer, side calls, kills-per-map). Pooled read through 12-03: map layer (H2), gap-predicts-gap (H3) and hit-rate-rises-with-lean (H4) supported; "posted rounds run high" (H1) and "projection beats the line on error" (H5) contradicted; H6 inconclusive. Everything after 2026-10-16 is confirmatory; 10-16 and earlier is exploratory.

## 4. Forward test of the agreement-score top 6 (spec 1.2, `docs/forward-test.md`)

Per leg, on the base model's side: one point each for (A) adj model on the same side, (B) lean >= 15, (C) 3+ registered rules flag it (H10 does not count), (D) CS2 only: player's own last-10 (our bo3.gg history, series before the slate date, at least 8) is 70%+ on that side. Six best by score, then rule-cell rate (earlier slates only), then lean; **one leg per player**; candidates exclude `[NO MARKET]` matches and matches already started at freeze. Frozen right after the plays freeze; compared with the six biggest leans and with H18. Read once at 100 graded picks; supported only if the Wilson lower bound is above 50% and the rate is at least 58%. First counted night: 2026-12-05.

## 5. Tracking-only markets (not registered)

* **First Bloods (CS2 Maps 1-2):** PrizePicks line; graded on first kills summed over maps 1 and 2 (HLTV "Op.K-D" first number; bo3.gg `first_kills` is the second route, about one lower on ~2% of players). Whole-number lines can push.
* **AWP Kills (CS2 Maps 1-2):** HLTV AWP kill matrix (bo3.gg has no weapon data). Own history comes from the builder's HLTV pulls.
* **Combo (two-player) lines, alternate (goblin/demon) lines:** ignored.

## 6. Settlement conventions

* **Site project:** CS2 settles on **bo3.gg**, because HLTV is behind Cloudflare and is never routed around from here. Valorant vlr.gg, LoL gol.gg, Dota 2 OpenDota. Settled values are never overwritten, except by the audited `--override` (used once: the four MGC v SAW Youngsters legs on 12-03b, switched to HLTV because the two sites disagree on a map score).
* **Builder:** CS2 settles on **HLTV** with bo3.gg as the second route (its 12-04 amendment), PrizePicks grading off HLTV. HLTV reads higher than bo3 by exactly 1 on about 5% of CS2 player-maps (never lower), which flips a result only when a line sits on the half-point below it. 15 differences on 12-03 were exactly 1; the only result flips were on one match whose map score differs between the sites.
* **Pushes** (actual equals line) are excluded from every record. **DNP:** a player who started neither map is void (builder) / left unsettled (site project); neither counts.
* **Name joins:** board handles that differ from the source (jresy = Weirdaimm on bo3, 1ndra = Indra on vlr, Techno = techno4k, device = dev1ce) are handled by an alias table in `pipeline/names.py`; send the builder's join list when it differs.

## 7. Capture and freeze conventions

* **Freeze before the first start** of the matches in the file, and say so: plays are frozen the minute the slate is imported, and any match already started is recorded as late. 12-05's file arrived 35 minutes after three no-market matches began.
* **Lines move before the freeze:** PrizePicks timestamps lines minutes to hours ahead of PickFinder's board (12-01 to 12-05: between 2% and 13% of legs moved between capture and freeze). The Log keeps the frozen line; `python -m pipeline.ppboard --snapshot --compare` records what moved.
* **Partial days:** a day delivered in parts is imported as `<date>`, `<date>b`, `<date>c`; the workbook date does not change. Matches are never repeated across parts.
* **PrizePicks feed:** `docs/prizepicks-feed.md` (public, no key; `description` is the opponent, standard odds_type only, pre-game only, `display_name` can be empty).

## 8. Where the two are probably out of sync (to confirm with the builder)

1. **Rule registry:** the builder's own tests ("Streak", "L10 80+" (T1/T4), "POP", "Differential", "Veto sim", "Buckets") are a separate framework from H1-H18 above. Which of ours does it mirror, and are the definitions identical (for example does "L10 80+" use PickFinder's PF L10 as a fraction, on the same legs, with the same side)?
2. **Counted-slate numbers differ** (builder said "counted slate 52" on 12-03; this project is at 50 slates). Agree what counts as a slate (we split B/C parts) and from which date.
3. **Settlement source** (HLTV vs bo3.gg), and whether pushes and DNP treatment match; we now have one audited override.
4. **Uncalculated workbooks** on 12-03B, 12-04 and 12-05 (and 12-05 MOBA); the builder should recalculate before upload.
5. **Missing matches:** `[NO MARKET]` and PickFinder-missing matches (Astralis v BetBoom, FURIA v 1win on 12-04). Should the workbook enumerate from PrizePicks, as the builder's framework does?
6. **Missing shadow and MOBA workbooks** on several days (no shadow 12-03 to 12-05; no MOBA 11-30, 12-01..12-04).
7. **Freeze timing:** the workbook was uploaded 35 minutes after the first 12-05 start; ask for it earlier, or accept `[NO MARKET]` legs being the only late ones.
8. **Names:** which source's spelling is the key for a player (PrizePicks, PickFinder or HLTV).
