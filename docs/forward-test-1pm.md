# Forward test, one-leg-per-match 5-pick variant (spec 3.0)

**Declared 2026-12-08, first frozen slate 2026-12-09.** A sibling of the 6-pick test (`docs/forward-test.md`, spec 1.2) and the 5-pick test (`docs/forward-test-5pick.md`, spec 2.0), both of which keep running unchanged. 2026-12-08 stays as frozen (the six picks, with two legs each in SHIN v paiN and Abyssal v GZ); nothing is added to it.

## Why
The 12-08 slip has five headshot unders and two matches with two legs each. Legs in one match share a map, a pace and a round total, so they tend to hit or miss together and the slip behaves like fewer independent legs. History shows no side edge on the main rule (agree10: over 54.1% / under 54.2% on HS, 54.1% / 53.3% on Kills), so spreading the slip across matches costs nothing in expected hit rate. It reduces the correlation, not the breakeven (54.25%).

## The selection
The **same ranking** as the 6-pick test (score A+B+C+D, then the rule-cell shrunk rate from earlier slates, then lean; no-market and already-started matches excluded), in two passes:
1. **Spread first.** Walk the ranking from the top, keeping a leg only if neither its player nor its match is already on the slip. Stop at five.
2. **Fill if short.** If a thin slate leaves the slip short of five, fill the open places with the best-ranked remaining legs, still one per player and now **at most two per match**. Two legs in one match are used only when no better-spread option exists.
The result is listed in ranking order. It is frozen with the other picks under `variant_1pm` in `data/forward/<slate>.json`, at the same time and on the same data.

## Short nights
A night is short only if fewer than five distinct players are eligible, which should be rare. A short night is frozen and graded at pick level, never counted as a slip (the 5-pick payouts do not apply); `short_nights` is reported in `site/data/forward.json`.

## What counts
Nights frozen from **2026-12-09** on. Dry runs never count. A slip is complete only when all five are graded (a push or a pending leg leaves it open and unpaid), as in spec 2.0.

## Hypotheses and stopping rule
* **G3 (primary, pick level):** the variant's picks beat breakeven, 54.25%. Read once at **100 graded picks**. Supported only if the Wilson 95% lower bound is above 50% **and** the rate is at least 58%, the same bar as G1.
* **G4 (comparison, reported only):** variant against spec 2.0 on the nights both exist: hit rate and mean payout per full slip. The two share most of their legs, so they are **not independent**, and a gap between them is not evidence of anything until it is large and persistent. Expected: the variant's per-leg rate is a little lower (it drops some top-ranked legs), its slip results less clustered.
* Interim numbers (`variant_1pm` in `site/data/forward.json`) are not a result.

## What it does not do
It feeds no Log, play, registered rule or evaluation. No spec edit once the first counted night has been scored.
