# HLTV captures supplied by the workbook builder (tracking only, not registered)

* `fk_history_2026-12-02_to_12-06.psv` (sha256 `79b664d1166e745e5fd5725dd35f7c0d9c4ce0dd9036380b737433e52725be26`): one row per player per map, 51 CS2 matches, 123 maps, 1,230 player-maps: HLTV first kills (Op.K-D), first deaths, the first-kill matrix, AWP kills and total kills.
* `fk_players_2026-12-02_to_12-06.psv` (sha256 `0da8f336b28b469d95c101feb6a64bd6f2ca0b1346c18594e078de6498ce75c3`): one row per player, with Maps 1-2 first kills and AWP kills per series.

Checked here on 2026-12-07 against our bo3.gg history: of 116 maps found in both, 106 have identical first kills for every player; 18 of 1,137 player-maps differ (HLTV one higher on all but the 12-03 Nuke map, where the two sources appear to pair different maps). No AWP count exceeds that player's total kills. Source of AWP counts is HLTV only (bo3.gg has no weapon data).
