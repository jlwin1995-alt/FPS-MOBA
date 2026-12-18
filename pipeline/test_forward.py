import json, os, tempfile, unittest
from datetime import datetime, timezone
from pipeline import forward as F


def log_row(match, player, mk, line, po, pa, res):
    return {"Match": match, "Player": player, "Market": mk, "Line": line, "P(over)": po, "P(over) adj": pa, "Result": res}


def write(root, slate, rows, rules, results=True):
    os.makedirs(f"{root}/log", exist_ok=True); os.makedirs(f"{root}/plays", exist_ok=True)
    json.dump({"fps": rows, "moba": []}, open(f"{root}/log/{slate}.json", "w"))
    json.dump({"rules": rules, "moba_rules": {}}, open(f"{root}/plays/{slate}.json", "w"))


def leg(match, player, mk, line, side):
    return {"match": match, "player": player, "market": mk, "line": line, "side": side}


class Forward(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        m = "VAL · A vs B"
        # slate 1 (settled): two H8 overs, one wins
        write(self.t, "2026-12-01", [log_row(m, "p1", "Maps 1-2 Kills", 20, .8, .8, "OVER"), log_row(m, "p2", "Maps 1-2 Kills", 20, .8, .8, "UNDER")],
              {"agree10": {"legs": [leg(m, "p1", "Maps 1-2 Kills", 20, "OVER"), leg(m, "p2", "Maps 1-2 Kills", 20, "OVER")]}})
        # slate 2: strong leg (all 4 signals except last-10 which is CS2 only), weak legs
        rows = [log_row(m, "q1", "Maps 1-2 Kills", 20, .9, .9, None), log_row(m, "q2", "Maps 1-2 Kills", 20, .52, .45, None), log_row(m, "q3", "Maps 1-2 Kills", 20, .2, .22, None)]
        rules = {r: {"legs": [leg(m, "q1", "Maps 1-2 Kills", 20, "OVER")]} for r in ("agree10", "agree20", "under_core")}
        rules["all_under"] = {"legs": [leg(m, "q2", "Maps 1-2 Kills", 20, "UNDER")]}
        write(self.t, "2026-12-02", rows, rules)

    def kw(self):
        return dict(log=f"{self.t}/log", plays=f"{self.t}/plays")

    def test_cells_use_only_earlier_slates(self):
        c = F.cells_before("2026-12-02", **self.kw())
        self.assertEqual(c[("agree10", "OVER", "Kills")], [1, 2])
        self.assertEqual(F.cells_before("2026-12-01", **self.kw()), {})

    def test_scoring_signals_and_h10_not_counted(self):
        cand, _ = F.candidates("2026-12-02", {}, **self.kw())
        by = {c["player"]: c for c in cand}
        self.assertEqual((by["q1"]["A"], by["q1"]["B"], by["q1"]["C"], by["q1"]["D"]), (1, 1, 1, 0))
        self.assertEqual(by["q1"]["score"], 3)
        self.assertEqual(by["q2"]["A"], 0)                       # base over, adjusted under
        self.assertEqual(by["q2"]["C"], 0)                       # only H10 flags it, and H10 does not count
        self.assertEqual(by["q1"]["cell"], .5)                    # (1 + 10) / (2 + 20): one hit in two plays on the earlier slate, shrunk toward 50%

    def test_one_leg_per_player(self):
        ranked = [dict(player="a", market="K"), dict(player="a", market="HS"), dict(player="b", market="K")]
        out = F.one_per_player(ranked)
        self.assertEqual([(c["player"], c["market"]) for c in out], [("a", "K"), ("b", "K")])

    def test_one_leg_per_match(self):
        r = [dict(player="a", match="M1"), dict(player="b", match="M1"), dict(player="c", match="M2"), dict(player="a", match="M3"), dict(player="d", match="M3")]
        self.assertEqual([c["player"] for c in F.one_per_match(r, n=3)], ["a", "c", "d"])     # b shares M1 with a; d takes M3
        self.assertEqual([c["player"] for c in F.one_per_match(r, n=4)], ["a", "b", "c", "d"])  # short: the second pass lets M1 carry a second leg, still one per player
        self.assertEqual(len(F.one_per_match(r, n=5)), 4)                                       # only four distinct players exist

    def test_slip_payouts(self):
        self.assertEqual(F.slip([1, 1, 1, 0, 1, 0], 5, F.PAY[5]), (4, 5, 2))
        self.assertEqual(F.slip([1, 1, 1, 1, 1, 0], 5, F.PAY[5]), (5, 5, 10))
        self.assertEqual(F.slip([1, 1, 1, 0, 1, 0], 6, F.PAY[6]), (4, 6, 0.4))
        self.assertEqual(F.slip([1, 1, None, 1, 1, 1], 5, F.PAY[5])[2], None)       # a pending leg leaves the payout open
        self.assertEqual(F.slip([1, 0, "push", 1, 0, 1], 6, F.PAY[6]), (3, 5, 0.4))     # a push voids: 6 shrinks to a 5-pick, 3 of 5 pays 0.4
        self.assertEqual(F.slip([1, 1, 1, "push", 0, 1], 6, F.PAY[6]), (4, 5, 2))       # 12-08: 4 of the 5 left -> 2x
        self.assertEqual(F.slip([1, 1, 1, "push", 0], 5, F.PAY[5]), (3, 4, 2))        # 5 shrinks to a 4-pick; 3 of 4 = 2x (stated payout)
        self.assertEqual(F.slip([1, 1, 1, "push", 1], 5, F.PAY[5]), (4, 4, None))      # 4 of 4 has no stated payout: left open

    def test_freeze_never_rewrites_and_score_marks_results(self):
        fwd = f"{self.t}/fwd"
        now = datetime(2026, 12, 2, tzinfo=timezone.utc)
        rec = F.freeze("2026-12-02", {}, fwd=fwd, now=now, **self.kw())
        self.assertEqual(rec["picks"][0]["player"], "q1")
        with self.assertRaises(SystemExit):
            F.freeze("2026-12-02", {}, fwd=fwd, now=now, **self.kw())
        self.assertEqual(F.outcome("OVER", "OVER"), 1)
        self.assertEqual(F.outcome("PUSH", "OVER"), "push")
        self.assertIsNone(F.outcome(None, "OVER"))
        self.assertEqual(F.wilson(0, 0), None)
        self.assertEqual(len(F.wilson(31, 49)), 2)

    def test_void_leg_is_a_push_for_the_slip(self):
        self.assertEqual(F.outcome("VOID", "OVER"), "push")
        self.assertEqual(F.outcome(None, "OVER"), None)                                  # no result yet is still pending
        self.assertEqual(F.slip([1, "push", 1, 1, 1, 1], 6, F.PAY[6]), (5, 5, 10))       # 12-17: lake void, 5 of the 5 left on a 6-pick slip pays the 5-pick table: 10x (the user's real slip paid $50 -> $500)

    def test_conf_picks_rank_by_lean_only_and_spread(self):
        mk = lambda p, m, lean, score=0: dict(player=p, match=m, lean=lean, score=score)
        cand = [mk("a", "M1", 30, 0), mk("b", "M1", 28, 4), mk("c", "M2", 20), mk("d", "M3", 16), mk("e", "M4", 15), mk("f", "M5", 14.9, 4), mk("g", "M6", 40)]
        out = F.conf_picks(cand)
        self.assertEqual([c["player"] for c in out], ["g", "a", "c", "d", "e"])   # lean order, one per match, f is under the 15 floor, score is ignored
        self.assertEqual([c["player"] for c in F.conf_picks(cand[:3])], ["a", "b", "c"])  # short: the second leg of M1 only fills, listed in ranking order


if __name__ == "__main__":
    unittest.main()
