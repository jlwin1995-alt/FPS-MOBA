# Forward test: the agreement-score top 6 (spec version 1.2)

**Declared 2026-12-04**, after a one-off blind look-back over 2026-11-26..12-03b (31 of 49, 63%; the six biggest leans alone went 30 of 47; H18 went 45 of 75). That look-back is descriptive. This test is the confirmatory one. The spec below is not edited once the first counted slate has been frozen; a change means a new spec version and a new tally.

**Amendment 1.1, 2026-12-05, before any slate had been counted:** the first real freeze (2026-12-05) showed the v1 candidate pool was wrong. The workbook carries "[NO MARKET]" matches (no PrizePicks line, so nothing to play) and matches that had already started when the freeze ran. Candidates now exclude both, and the six biggest leans and H18 comparison sets are filtered the same way. The 12-04 dry run and the 12-05 trial freeze stay uncounted. No other change.

**Amendment 1.2, 2026-12-05, before any of that night's matches began:** a slip takes one leg per player, and the 1.1 picks held alex666 twice (HS and Kills). The picks, and the six-biggest-leans comparison, now keep only a player's best-ranked leg and fill the six from the next players down. The registered H18 set is unchanged. The 12-05 freeze was redone under 1.2 before the first lock.

## The selection (frozen before play, every slate)
For each leg of the slate's Log (FPS and MOBA), on the base model's own side (the side of the base P(over)), one point each:

| | Signal |
|---|---|
| A | the round-differential (adjusted) model is on the same side |
| B | the base model's lean is 15 points or more |
| C | three or more registered rules flag the leg (H10 does not count) |
| D | CS2 only: the player's own last-10 (our bo3.gg history, series before the slate's date, at least 8 of them) has 70% or more on that side |

The **picks** are the six best by score (one leg per player), then the best rule-cell rate (each cell shrunk toward 50% with 20 pseudo-plays, using only slates sorted before this one), then lean. Two comparison sets are frozen at the same moment: the **six biggest leans** and the registered **H18 top 12**.

## When it counts
`python -m pipeline.forward --freeze --slate <id>` right after the slate is imported and its plays are frozen, before the first start. Candidates are the legs of matches that have a PrizePicks line and have not started when the freeze runs, so a night frozen after the first lock still picks only from matches that have not begun; every input is something known before play. `--dry` leaves a night out of the tally. One record per slate id, so a day with a B and C file gets a record for each. A frozen file is never rewritten. `--dry` freezes a trial that is never counted (used for 2026-12-04, whose first lock had already passed when the tooling was built; the first counted slate is the next one frozen before play).

## Scoring
After the slate is settled, `--score` writes each pick's result into the same file (pending legs fill in on a later run). Pushes are not graded. `--tally` rebuilds `site/data/forward.json`: per slate and in total, picks vs the six biggest leans vs H18 vs every leg of the counted slates, with a Wilson 95% interval.

## Hypotheses and stopping rule
* **F1 (primary):** the picks' hit rate beats breakeven, 54.25%. Read at **100 graded picks** (about 17 slates), once. The interval is reported next to the rate; F1 is supported only if the Wilson 95% lower bound is above 50% **and** the rate is at least 58%.
* **F2 (secondary, reported only):** the picks beat the six biggest leans on the same slates. The look-back suggests they will not.
* Interim numbers are shown on `site/data/forward.json` but are not a result and do not stop or change the test.

## What it does not do
It feeds no Log, no play, no registered rule and no evaluation. The own last-10 is our bo3.gg history and differs from PickFinder's.
