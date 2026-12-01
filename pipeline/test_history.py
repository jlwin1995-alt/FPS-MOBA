import os, tempfile, unittest
from datetime import datetime, timezone
from pipeline import history as H

M = dict(id=1, slug="a-vs-b", start_date="2026-11-01T12:00:00.000+00:00")
P = lambda n: dict(name=n, alias=n, team="A" if n < "f" else "B", kills=10, hs=4, deaths=9, fk=2, fd=1, steam=n)
R = dict(maps=[dict(n=1, map="de_x", rounds=24, winner="A", score=[13, 11], state="done", players=[P(c) for c in "abcdefghij"])],
         checks=[dict(map=1, players_ok=True, kills_vs_deaths_ok=True, hs_le_kills=True, rounds_ok=True)], route2=dict(players=10, mismatched=0))
EMPTY = dict(maps=[dict(n=1, map="de_x", rounds=None, winner=None, score=[None, None], state="done", players=[])],
             checks=[dict(map=1, players_ok=False, kills_vs_deaths_ok=False, hs_le_kills=True, rounds_ok=False)], route2=dict(players=0, mismatched=0))


class History(unittest.TestCase):
    def test_compact_marks_ok_and_empty(self):
        self.assertTrue(H.compact(M, R)["ok"])
        r = H.compact(M, EMPTY)
        self.assertFalse(r["ok"])
        self.assertEqual(r["maps"][0]["players"], [])

    def test_run_resumes_and_does_not_refetch(self):
        calls = []
        def maps(m): calls.append(m["id"]); return R
        now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as t:
            fetch = lambda a, b: [M]
            self.assertEqual(H.run("x", "y", t, now, fetch, maps), 1)
            self.assertEqual(H.run("x", "y", t, now, fetch, maps), 0)
            self.assertEqual(calls, [1])
            self.assertEqual(len(H.load_day("2026-11-01", t)), 1)

    def test_records_without_first_kills_are_refetched_once(self):
        calls = []
        def maps(m): calls.append(m["id"]); return R
        now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as t:
            fetch = lambda a, b: [M]
            old = H.compact(M, R)
            for g in old["maps"]:
                for p in g["players"]: del p["fk"], p["fd"]
            H.save_day("2026-11-01", [old], t)
            self.assertEqual(H.run("x", "y", t, now, fetch, maps), 1)
            self.assertEqual(H.run("x", "y", t, now, fetch, maps), 0)
            self.assertEqual(H.load_day("2026-11-01", t)[0]["maps"][0]["players"][0]["fk"], 2)

    def test_empty_recent_match_is_refetched_old_one_is_not(self):
        calls = []
        def maps(m): calls.append(m["id"]); return EMPTY
        with tempfile.TemporaryDirectory() as t:
            fetch = lambda a, b: [M]
            H.run("x", "y", t, datetime(2026, 11, 2, tzinfo=timezone.utc), fetch, maps)
            H.run("x", "y", t, datetime(2026, 11, 3, tzinfo=timezone.utc), fetch, maps)          # still within 3 days: fetched again
            H.run("x", "y", t, datetime(2026, 12, 1, tzinfo=timezone.utc), fetch, maps)          # old and empty: kept as it is
            self.assertEqual(calls, [1, 1])


if __name__ == "__main__":
    unittest.main()
