import json, os, tempfile, unittest
from pipeline import ppboard as B
from pipeline.sources import prizepicks as PP

FEED = os.path.join(os.path.dirname(__file__), "testdata", "pp_board_cs2.json")


class Market(unittest.TestCase):
    def test_names(self):
        self.assertEqual(PP.market("MAPS 1-2 Headshots"), "Maps 1-2 HS")
        self.assertEqual(PP.market("MAPS 1-3 Kills"), "Maps 1-3 Kills")
        self.assertEqual(PP.market("MAP 1 Kills"), "Map 1 Kills")
        self.assertIsNone(PP.market("Fantasy Score"))


class Parse(unittest.TestCase):
    def test_keeps_standard_pregame_only(self):
        legs, skipped = PP.parse(json.load(open(FEED)), "CS2")
        self.assertEqual(len(legs), 5)
        self.assertEqual(skipped, {"alternate line": 1, "stat Fantasy Score": 1})
        self.assertTrue(all(l["start"].endswith("+00:00") for l in legs))
        self.assertEqual(PP.opponent("100 Thieves MAPS 1-2"), "100 Thieves")
        self.assertTrue(all(l["opp"] and l["opp"] != l["team"] for l in legs))


class Compare(unittest.TestCase):
    def snap(self):
        legs, _ = PP.parse(json.load(open(FEED)), "CS2")
        return dict(captured_utc="t", legs=legs)

    def test_same_moved_off_board(self):
        s = self.snap()
        k = next(l for l in s["legs"] if l["player"] == "KaiR0N-" and l["market"] == "Maps 1-2 Kills")
        log = [dict(Match="CS2 · A vs B", Player="KaiR0N-", Market="Maps 1-2 Kills", Line=k["line"]),
               dict(Match="CS2 · A vs B", Player="khaN", Market="Maps 1-2 Kills", Line=99),
               dict(Match="CS2 · A vs B", Player="nobody", Market="Maps 1-2 Kills", Line=10)]
        r = B.compare(log, s)
        self.assertEqual([x["status"] for x in r["legs"]], ["same", "moved", "off board"])
        self.assertEqual(r["counts"], dict(same=1, moved=1, off_board=1, ambiguous=0))

    def test_same_player_two_games_with_different_lines_is_ambiguous(self):
        s = self.snap()
        a = dict(s["legs"][0]); b = dict(a, line=a["line"] + 1)
        r = B.compare([dict(Match="CS2 · A vs B", Player=a["player"], Market=a["market"], Line=a["line"])], dict(captured_utc="t", legs=[a, b]))
        self.assertEqual(r["legs"][0]["status"], "ambiguous")


class Snapshot(unittest.TestCase):
    def test_writes_file_and_empty_writes_nothing(self):
        with tempfile.TemporaryDirectory() as t:
            p = B.snapshot("2026-12-01", FEED, "CS2", raw=t)
            self.assertTrue(os.path.exists(p))
            for extra in ("moves.json", "l10.json", "99990101T000000Z.raw.json"):      # later-sorting files that are not snapshots
                open(os.path.join(t, "2026-12-01", extra), "w").write("{}")
            self.assertEqual(B.latest("2026-12-01", raw=t), p)
            self.assertEqual(json.load(open(p))["counts"], {"CS2": 5})
            rawf = json.load(open(p[:-5] + ".raw.json"))
            self.assertEqual(len(rawf["leagues"]["CS2"]["data"]), 7)          # the unfiltered feed: the alternate and the other stat are still there


if __name__ == "__main__":
    unittest.main()
