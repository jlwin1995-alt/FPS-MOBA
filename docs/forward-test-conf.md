# Forward test, confidence-ranked 5-pick variant (spec 4.0)

**Declared 2026-12-15, first frozen slate 2026-12-16.** A third sibling beside the 6-pick test (spec 1.2), the 5-pick test (spec 2.0, `docs/forward-test-5pick.md`) and the one-per-match variant (spec 3.0, `docs/forward-test-1pm.md`). All three keep running unchanged. 2026-12-15 and earlier are never touched.

## Why
A look back over the per-slate evaluations (6,918 graded legs, 2026-10-16 to 2026-12-13, pushes excluded) found:
* The model's side is right on 51.2% of all legs, 49.5% when P(over) is within 0.10 of 50%, and **55.3% (814/1,473, ±2.5) when it is 0.15 or more away**. The 0.15+ bucket held in both halves of the sample (54.4% earlier, 56.7% later), for HS (54.5%) and Kills (55.9%), and on both sides.
* The rule-flag score used by specs 1.2/2.0/3.0 adds up rules, some of which point the other way (the known C-point flaw), and did not beat plain confidence in a backtest: the five most confident legs per night, one per match, hit **55.9% (109/195, 39 nights)**.
* A last-10 agreement filter was tried and **not** kept: it lowered that backtest to 50.6%. Map 1 overs (model-over right 46.4%) are noted as a caution but are not a rule here, because the effect was unstable (37% early, 50% late).

All of this was found on data already seen, so it is **exploratory**. This spec exists to test it forward, where it cannot be fitted.

## The selection
1. **Eligible:** a leg with lean = |P(over) − 0.5| × 100 of **at least 15**, in a match that has not started, with a PrizePicks line (the same exclusions as the other specs).
2. **Rank:** by lean, highest first, ties by player name. Score A+B+C+D, rule flags and the rule-cell rate play no part.
3. **Spread:** the 3.0 selection on that ranking: keep a leg only if neither its player nor its match is already on the slip, stop at five; if that leaves it short, fill with the best remaining legs, one per player and at most two per match. Listed in ranking order.
4. Frozen with the other picks as `variant_conf` in `data/forward/<slate>.json`, at the same time and on the same data. No Map 1 / Maps 1-2 / title restriction.

## Short nights
Fewer than five eligible legs. Frozen and graded at pick level, never counted as a slip (`short_nights` is reported).

## What counts
Nights frozen from **2026-12-16**. Dry runs never count. The slip uses the 5-pick payouts and amendment 2.1 (a push is a void; a pending leg leaves it open; a size with no stated table stays open), as in spec 2.0.

## Hypotheses and stopping rule
* **K1 (primary, pick level):** the variant's picks beat breakeven, 54.25%. Read once at **100 graded picks**. Supported only if the Wilson 95% lower bound is above 50% **and** the rate is at least 58%, the same bar as G1 and G3. The backtest rate (55.9%) is below that bar, so a pass needs the rule to do better going forward than it did in-sample.
* **K2 (comparison, reported only):** against specs 2.0 and 3.0 on nights where all exist. They share some legs, so they are not independent.
* Interim numbers (`variant_conf` in `site/data/forward.json`) are not a result.

## What it does not do
It feeds no Log, play, registered rule or evaluation, and changes none of the other picks. No spec edit once the first counted night has been scored.
