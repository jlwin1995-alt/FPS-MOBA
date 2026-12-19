# Results — slate 2026-12-18 (final)

**Settled in three passes** from the frozen logs in `fz_2026-12-18.zip`:
- 2026-12-18 21:47 UTC: everything finished by then (part 1).
- 23:50 UTC: LYNX–Z10 (Dota).
- 2026-12-19 ~02:57 UTC: WaR–MARS, after the 12-19 freeze.

CS2 settles on HLTV, with kills cross-checked against HLTV's kill matrix; bo3.gg is still blocked. Valorant settles on vlr.gg. Dota
settles on OpenDota (games 1 and 2), with each player's OpenDota match history as route 2.

- **MGC–FNC was settled while the Bo5 was still going.** Its props are Maps 1-3, and maps 1-3 were final on HLTV, with stats pages,
  when they were captured. Map 4 was live and had no stats link, so nothing from it was read. FNC won 3-1.
- **WaR–MARS:** maps 1 and 2 were played (WaR 16-14 Ancient, MARS 13-5 Inferno). HLTV lists map 3 as "Default", 1-0 to Without a
  Roof, with no stats link. The Maps 1-2 props need only the two played maps; the "Default" holder was dropped before settling.

## The record

- **152 registered legs:** 74 over, 73 under, 2 push, 3 void.
  - CS2 (104): 58 over, 45 under, 1 push (Dragon Maps 1-2 HS 15).
  - Valorant (31): 12 over, 18 under, 1 void.
  - Dota (17): 4 over, 10 under, 1 push (Hduo Kills 6), 2 void.
- **By market:**
  - CS2 Maps 1-2 Kills 21/28 over (75.0%), Maps 1-2 HS 20/28 (71.4%).
  - CS2 Map 1 Kills 5/15, Map 1 HS 5/12 (the two Bo1s); Maps 1-3 Kills 4/10, Maps 1-3 HS 3/10.
  - Valorant Maps 1-2 Kills 12/30; Dota Maps 1-2 Kills 4/14.
- **Voids:**
  - **Rarga (Aurora Gaming) did not play.** d3nZ played both maps for Aurora on vlr; Rarga is on neither map roster. Kills 30.5 void.
  - **queezy (HULIGANI) did not play.** HULIGANI fielded an unnamed account (296226696) in games 1 and 2. queezy's own account
    (206097366, confirmed as queezy on HULIGANI's 12-06 and 12-07 games, which match his PickFinder gamelog kill for kill) is in
    neither game. Kills 7.5 void.
  - **QBFY (LYNX) did not play.** His account (276449590, named QBFY in LYNX's 12-04 game against HULIGANI, with the 1 kill his
    gamelog shows) is in neither game; everlastingHaru played. Kills 7.5 void.
- **Match spread:** CGN–TL 5/5 over (CGN lost 12-14, 11-13), HT–WBT 16/19 (a 19-17 overtime Cache), HOTU–LG 14/20, WaR–MARS 11/16
  (a 16-14 overtime Ancient), against BBL–M8 2/9, FUT–Aurora 2/9, LYNX–Z10 0/7 and CW–TYLOO 6/18.
- **Results:**
  - Bo1: FLY over Stallions 13-4 (Dust2); TYLOO over CW 13-6 (Cache).
  - 2-0: ENVY over 9INE, HOTU over LG, WBT over HT; FUT over Aurora, SGE over MDR, TL over CGN, M8 over BBL (Valorant).
  - 3-1: FNC over MGC (13-5 Dust2, MGC 13-11 Anubis, 13-7 Cache, 13-8 Ancient).
  - WaR over MARS 2-1, with map 3 by default.
  - Dota: HULIGANI over CH 2-1 (CH took game 1); LYNX–Z10 1-1 after two games (Z10 game 1, LYNX game 2).

## Step 0

- **HLTV:**
  - Seven matches, 13 maps.
  - CT + T equals the total on all 130 player-maps.
  - The kill matrix equals the map-stats kills on all 53 graded CS2 Kills legs. HS rests on the CT + T identity.
  - Every map-stats link belonged to its own match; nothing was dropped. Lineups match the freeze.
  - The first part-1 capture stalled on 403s from the stats pages; a stats page was re-opened and loaded on its own, and the capture
    was rerun. On 12-19 HLTV showed Cloudflare's "Verifying… / Stuck?" check; it was left untouched and had cleared by 02:48.
- **Valorant:** t + ct equals both on all 80 player-maps; the "all" tab equals the sum of maps for all 40 players.
- **Dota:** all four games found by team name and series; route 2 (each player's OpenDota history) agrees on all 15 graded legs.
  Team scores exceed the players' kill sums by one or two in four of the games, as usual (deaths to creeps and towers).
  - **Two name joins checked game by game:** Hduo = "Till The End" (185059559) and niche = an unnamed account (170809075). Each
    account's 12-17 games against HULIGANI and CH match the PickFinder gamelog kill for kill (Hduo 1, 3 and 1, 3; niche 9, 7 and 2, 19).
- **Capture hashes:** `hltv_settle_2026-12-18_a.json` (page hash 2175732300) and `hltv_settle_2026-12-18_b.json` (3594478694), both
  verified on both sides.

## Tests

1. **Streak (slate 73):**
   - Cold went 2/3 under (Dragon 30, BatuJnAX 23; tyr1k- went over with 43).
   - Hot went 0/3 over (mellojul 13, trexx 27, starxo 15).
2. **L10 80+ (counted slate 66):**
   - Eligible went 7/10 over (expected 3.89, lift +31.1): CS2 5/6, VAL 2/2, Dota 0/2.
   - The mirror went 4/6 under (expected 2.79).
3. **POP (counted slate 64):**
   - Popular-over went 3/8 (expected 3.23). Popular-under went 2/4.
   - Of the three legs with 5+ picks: L1haNg HS 15 (popular over, hit), nettik HS 5 (popular over, miss), AZUWU HS 21 (popular under,
     miss).
   - Moved since open: up 2/6 over, flat 66/129, down 6/12.
   - Full CS2 teams: 4, of which 1 fell under its line-sum; pooled bias +19.1%.
4. **Grouping (tracking):** 5/12 hit (expected 5.88).
5. **Differential (CS2 Maps 1-2 Kills, 3 matches):**
   - **The registered side lost the rounds:** HT −7 (17-19, 8-13). HT went 4/5 over, WBT 5/5.
   - WaR–MARS had no registered side (4 legs a side): MARS +6 on rounds went 3/4 over, WaR 2/4.
   - Ahead 12/14 over, behind 9/14. Gap +21.4, cluster CI [+20.0, +25.0] on 3 matches. Three clusters is too few for the interval to
     mean much.
6. **Dota q-adjustment (15 legs):** MAE 4.70 for the projection against 4.72 naive; both right on direction 4 of 14.
7. **Veto sim (tracking):** 5 of 12 map slots correct against 4 for the board's picks (mean D +0.17). MGC–FNC has no sim.
8. **Veto-sim shadow:** all 15 flips were in FLY–Stallions, CW–TYLOO and HOTU–LG. **The registered direction was right on 11 and the
   shadow's on 4.**
   - Running total by slate:

     | Slate | Shadow right | Registered right |
     |---|---|---|
     | 12-03 | 25 | 15 |
     | 12-04 | 25 | 15 |
     | 12-05 | 15 | 28 |
     | 12-06 | 17 | 14 |
     | 12-07 | 7 | 3 |
     | 12-08 | 11 | 6 |
     | 12-09 | 6 | 3 |
     | 12-10 | 14 | 19 |
     | 12-11 | 13 | 9 |
     | 12-12 | 11 | 6 |
     | 12-13 | 3 | 6 |
     | 12-15 | 12 | 5 |
     | 12-16 | 20 | 13 |
     | 12-17 | 13 | 20 |
     | 12-18 | 4 | 11 |

   - The shadow has won ten of the fifteen slates; the total is 196 to 173. The registered side has won the last two.
   - Across the 132 graded FPS legs with a projection, the registered direction was right on 74.
9. **Buckets (PAPER), 13 played maps:** v1 Brier 0.806, v2 0.801; total rounds error −0.41 and −0.27, MAE about 4.7.
10. **Underfav sides (logging):** favourite side 24/45 over, underdog 15/40.

No PrizePicks snapshot was supplied for 12-18, so there is no First Bloods or AWP grading.

Nothing proposed. Frozen gathering phase.
