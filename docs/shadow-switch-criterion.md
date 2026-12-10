# When to switch from the registered build to the veto-sim shadow

**Declared 2026-12-10, before the data can decide it.** This sets the bar for replacing the registered (live) build with the vetosim shadow (`data/shadow/vetosim/`). Nothing here switches anything today. No edit once a slate has been read against it, except to correct a mistake in the tooling.

## Where it stands (read on 2026-12-10)
Ten slates with a shadow frozen before play (11-26 to 12-02, 12-06, 12-08, 12-09), 1,044 legs. The two builds disagree on direction on 185 legs; the shadow was right on 98 (53.0%, Wilson 95% 45.8-60.0%), the live build on 87. Hit rate of each build's own side: live 49.7%, shadow 50.8%. Brier of P(over): live 0.2574, shadow 0.2606 (the shadow is worse). Binomial p about 0.46 treating legs as independent. Not a result.

## What counts
* Only slates whose shadow file was **committed before the first start**, as `data/shadow/vetosim/<slate>.json` (the commit time is the record). Slates without one are excluded, including the builder's own tally for 12-03 to 12-05 and 12-07, which we have no frozen shadow for.
* The comparison is the one `pipeline.shadow` already makes: legs where the two builds call opposite sides, each scored on its own side, pushes dropped.
* Freeze the shadow every night it arrives. A missing night is lost sample, not a reason to relax the bar.

## The criterion (all four, read once)
Read once the sample reaches **300 flipped legs** and not before:
1. The shadow is right on **at least 58%** of flipped legs.
2. The Wilson 95% lower bound for that rate is **above 50%**.
3. The shadow's pooled **Brier is lower** than the live build's over the same legs.
4. The shadow is not worse on the all-leg hit rate of each build's own side (it need not beat it).

`python -m pipeline.shadow` prints the running status (`switch criterion: ... met: True/False`), which checks 1 to 3; check 4 is read from its per-slate lines.

Reading it earlier and stopping when it looks good is not allowed; if the sample is read and the criterion fails, it is re-read at **500 flipped legs** and then closed. Slates are correlated within a match, so the interval above is optimistic; at the read, report the match-clustered interval as well.

## If it passes
Not an immediate switch. Run both builds on the same nights for **at least 10 slates** with the registered rules, plays and the forward test frozen on the live build as now. The shadow's own rule cells are built from those slates. Only then declare a switch, as a new spec with a start date; earlier slates stay on the live build's record. A switch resets the registered rules' pooled evidence (they were measured on the live build), so it is only worth it if the shadow's cells also clear their own bars.

## If it fails
The shadow stays a comparator. It feeds no play, Log or rule.

## Separate question: the maps
The veto sim names the played maps more often than the board's pair (builder tracking: 9 of 14 vs 7 on 12-07, 5 of 8 vs 5 on 12-08, 4 of 4 vs 2 on 12-09). That is a question about the map input, not about the legs, and it is not covered by this criterion. If the map input alone is worth adopting, it is declared as its own test.
