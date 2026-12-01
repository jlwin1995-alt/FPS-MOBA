import json, os, tempfile, unittest
from pipeline import l10 as L
from pipeline.names import handle_keys


def rec(start, p1, p2, name="dev1ce", alias="device", ok=True):
    pl = lambda n, k, h, f: dict(name=name, alias=alias, team="A", kills=k, hs=h, fk=f)
    return dict(id=start, slug="x", start=start, ok=True, maps=[dict(n=1, map="de_x", rounds=24, ok=ok, players=[pl(1, *p1)]), dict(n=2, map="de_y", rounds=24, ok=ok, players=[pl(1, *p2)])])


class L10(unittest.TestCase):
    def hist(self, recs):
        d = tempfile.mkdtemp()
        with open(f"{d}/2026-11-01.jsonl", "w") as f:
            for r in recs:
                f.write(json.dumps(r) + "\n")
        return L.load_history(d)

    def test_alias_and_series_sums(self):
        h = self.hist([rec("2026-11-01T10:00:00", (10, 4, 3), (12, 5, 2)), rec("2026-11-02T10:00:00", (20, 6, 1), (8, 2, 4))])
        leg = dict(player="device", team="100T", market="Maps 1-2 FB", line=4.5, start="2026-11-05T10:00:00")
        r = L.l10(h, leg)
        self.assertEqual((r["n"], r["over"], r["push"], r["under"]), (2, 2, 0, 0))      # 3+2 = 5 and 1+4 = 5, both over 4.5
        self.assertEqual(r["last"], [5, 5])

    def test_only_series_before_start_and_pushes(self):
        h = self.hist([rec("2026-11-01T10:00:00", (10, 4, 3), (12, 5, 3)), rec("2026-11-09T10:00:00", (1, 1, 9), (1, 1, 9))])
        leg = dict(player="dev1ce", team="x", market="Maps 1-2 FB", line=6, start="2026-11-05T10:00:00")
        r = L.l10(h, leg)
        self.assertEqual((r["n"], r["push"]), (1, 1))

    def test_not_ok_map_skipped_and_unknown_player(self):
        h = self.hist([rec("2026-11-01T10:00:00", (10, 4, 3), (12, 5, 3), ok=False)])
        self.assertEqual(L.l10(h, dict(player="device", team="x", market="Maps 1-2 Kills", line=20, start="2026-12-01"))["n"], 0)
        self.assertEqual(L.l10(h, dict(player="nobody", team="x", market="Maps 1-2 Kills", line=20, start="2026-12-01"))["note"], "no history")

    def test_handle_keys(self):
        self.assertIn("techno4k", handle_keys("Techno"))
        self.assertIn("kairon", handle_keys("KaiRon-"))


if __name__ == "__main__":
    unittest.main()
