import unittest
from pipeline import settle as S


class Override(unittest.TestCase):
    def test_replaces_only_settled_rows_and_keeps_the_old_value(self):
        log = [dict(Match="CS2 · A vs B", Player="p", Market="Maps 1-2 Kills", Line=28.5, Actual=26, Result="UNDER", Source="bo3.gg", Note=None),
               dict(Match="CS2 · A vs B", Player="q", Market="Maps 1-2 Kills", Line=20, Actual=None, Result=None, Source=None, Note=None)]
        items = [dict(match="CS2 · A vs B", player="p", market="Maps 1-2 Kills", actual=29, source="HLTV", reason="r"),
                 dict(match="CS2 · A vs B", player="q", market="Maps 1-2 Kills", actual=25, source="HLTV", reason="r")]
        done = S.override(log, items)
        self.assertEqual(len(done), 1)                         # the unsettled leg is left to the normal settle
        self.assertEqual((log[0]["Actual"], log[0]["Result"], log[0]["Source"]), (29, "OVER", "HLTV"))
        self.assertIn("from 26 (bo3.gg) to 29", log[0]["Note"])
        self.assertIsNone(log[1]["Actual"])
        self.assertEqual(done[0]["was"], 26)


class Fill(unittest.TestCase):
    def test_fills_only_unsettled_rows(self):
        log = [dict(Match="CS2 · A vs B", Player="p", Market="Maps 1-2 Kills", Line=28.5, Actual=26, Result="UNDER", Source="bo3.gg", Note=None),
               dict(Match="CS2 · A vs B", Player="q", Market="Maps 1-2 Kills", Line=20, Actual=None, Result=None, Source=None, Note="no stats")]
        items = [dict(match="CS2 · A vs B", player="p", market="Maps 1-2 Kills", actual=29, source="HLTV", reason="r"),
                 dict(match="CS2 · A vs B", player="q", market="Maps 1-2 Kills", actual=25, source="HLTV", reason="r")]
        done = S.fill(log, items)
        self.assertEqual([d["player"] for d in done], ["q"])
        self.assertEqual((log[0]["Actual"], log[0]["Result"]), (26, "UNDER"))          # a settled leg is not touched
        self.assertEqual((log[1]["Actual"], log[1]["Result"], log[1]["Source"]), (25, "OVER", "HLTV"))


if __name__ == "__main__":
    unittest.main()
