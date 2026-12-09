# Forward test, 5-pick slip version (spec 2.0)

**Declared 2026-12-07.** This is a sibling of the 6-pick test in `docs/forward-test.md` (spec 1.2), which keeps running unchanged. It changes one thing: the slip is **five** picks, not six.

## Why
The look-back over 2026-11-26..12-06 (12 slates, same rule, one leg per player, no-market legs excluded) went 47 of 70 on the picks, but the twelve 6-pick flex slips returned a mean of only 0.83x the stake (no 6/6; two 5/6; five 4/6 or 4/5 results at 0.4x), because the 25x tier needs a perfect night. Per-leg breakeven is the same for both sizes (about 54.2%: 5-pick flex 10x / 2x / 0.4x for 5 / 4 / 3 hits; 6-pick flex 25x / 2x / 0.4x for 6 / 5 / 4), so the pick-level hypothesis is unchanged. What changes is how often a slip returns its stake, assuming independent legs:

| Per-pick hit rate | 5-pick: EV of stake / chance the slip pays 1x or more / chance of a perfect slip | 6-pick: same three |
|---|---|---|
| 54.25% (breakeven) | 1.00x / 25% / 4.7% | 1.00x / 15% / 2.5% |
| 58% | 1.27x / 30% / 6.6% | 1.40x / 20% / 3.8% |
| 62% | 1.62x / 37% / 9.2% | 1.97x / 27% / 5.7% |
| 67% (the look-back) | 2.15x / 47% / 13.5% | 2.93x / 36% / 9.0% |

So the 5-pick slip pays back its stake more often (4 of 5 is enough) and lands a perfect slip more often, but it gives up expected value if the real hit rate is high. It is the lower-variance choice, not a higher-EV one.

## The selection
Exactly the 6-pick selection, taking the **first five** of the six frozen picks (the order is the ranking: score, then rule-cell rate from earlier slates, then lean; one leg per player; no-market and already-started matches excluded). Nothing is frozen separately: the nightly freeze already holds the ranked list, and `pipeline.forward --tally` reads its first five.

## What counts
Nights whose picks were frozen and still unscored when this spec was declared: **2026-12-07 onward**. 2026-12-05 and 12-06 are descriptive (already scored). A night's slip is complete only when all five are graded (a push or a pending leg leaves it open and it is not paid). Dry runs never count.

## Hypotheses and stopping rule
* **G1 (primary, pick level):** the first five picks beat breakeven, 54.25%. Read once at **100 graded picks (20 full slips)**. Supported only if the Wilson 95% lower bound is above 50% **and** the rate is at least 58%.
* **G2 (secondary, reported only):** the mean payout per full 5-pick slip is at least 1.0x of stake. With 20 slips this is very noisy (one perfect slip is 10x), so it informs and does not decide.
* The 6-pick test (F1) and this one use the same legs, so they are **not independent evidence**: a good or bad run shows up in both.
* Interim numbers in `site/data/forward.json` (`v2_five_pick`, `six_pick_slips`) are not a result.

## What it does not do
It feeds no Log, play, registered rule or evaluation. No spec edit once the first counted night under this version has been scored.

## Amendment 2.1 (2026-12-09): a push is a void
Declared after the first push (12-08 tucks HS 15, a whole-number line), before any rule or pick changed. A pushed leg no longer leaves the slip open: it is **voided**, and the slip is paid as the **smaller flex** of the legs that are left, as the app does. A pending leg still leaves the slip open. Pick-level hit rates (G1) are unchanged: pushes were already dropped from them.
* Payout tables (`PAY` in `pipeline/forward.py`): 6-pick 25 / 2 / 0.4 for 6 / 5 / 4 hits; 5-pick 10 / 2 / 0.4 for 5 / 4 / 3; **4-pick: 3 of 4 pays 2x** (stated by the user from the app on 2026-12-09). 4 of 4 and any size below 4 have no stated payout, so those slips stay open until one is given.
* Effect on the record: 12-08's first five (3 hits, 1 push, 1 miss) is a 4-pick at 3 of 4 = **2x**; the six (4 hits, 1 push, 1 miss) is a 5-pick at 4 of 5 = **2x**. Both were open before this amendment. Applies to all three slip tests (this one, spec 1.2, spec 3.0).
