import unittest
from lab import load, snapshot, coverage, Tracks
from lab_sp import clock
from lab_audit import report
from lab_team import timeline, BANNED


class HistoryTests(unittest.TestCase):
    def test_water(self):
        plan = load("water8")
        self.assertEqual(plan["observations"][-1], [155.05, "ines5", 23, 5, 0])
        self.assertEqual(plan["failed_check"]["game_t"], 157.15)
        data = timeline(plan, 155.05)
        self.assertFalse(data["errors"])
        self.assertEqual(data["units"]["イネス"]["pos"], (3, 0))
        self.assertEqual(data["units"]["マントラ"]["slot"], 3)
        self.assertNotIn("ミュルジス", data["units"])

    def test_rejected_glyph(self):
        a = load("seven23")
        self.assertEqual(a["failed_check"]["id"], "fortune")
        self.assertNotIn("Fortune", [e["value"] for e in a["glyphs"]])

    def test_swim(self):
        a = load("open30")
        tr = Tracks(a)
        self.assertTrue(tr.invulnerable(30, 155))
        self.assertFalse(snapshot(a, 155, tr, [30])["enemies"][0]["attackers"])
        self.assertEqual(coverage(a, 150, 157, tr, [30])["union"], 0)
        self.assertFalse(tr.invulnerable(30, 157.5))

    def test_hidden_not_captured(self):
        a = load("open30")
        a["cages"] = [dict(t=155, pos=[3, 1], skill_end=160)]
        self.assertEqual(Tracks(a).cages[0]["caught"], [])

    def test_held(self):
        a = load("held30")
        tr = Tracks(a)
        self.assertAlmostEqual(tr.at(30, 155)[1], 1)
        self.assertAlmostEqual(tr.ends[30], 161)
        self.assertEqual(coverage(a, 150, 164, tr, [30])["elemental_pair"], 6.667)

    def test_first_cost_and_sp(self):
        p = dict(
            profile="seven",
            contract="seven",
            events=[dict(op="deploy", t=0, name="クロージャ", pos=[2, 3], facing="up")],
        )
        self.assertEqual(timeline(p, 0)["dp"], -5)
        self.assertEqual(clock(p, 0)["units"]["クロージャ"]["sp"], 40)
        self.assertEqual(len(BANNED), 6)

    def test_sp_rate_changes(self):
        p = dict(
            loadout={"トラゴーディア": 3},
            events=[
                dict(op="deploy", name="トラゴーディア", t=0),
                dict(op="deploy", name="スズラン", t=2),
                dict(op="retreat", name="スズラン", t=5),
            ],
        )
        c = clock(p, 6)["units"]["トラゴーディア"]
        self.assertAlmostEqual(c["sp"], 37.2)
        self.assertAlmostEqual(c["ready_if_unchanged"], 8.8)

    def test_sp_lock(self):
        p = dict(
            strict_sp=True,
            dp=50,
            events=[
                dict(
                    op="deploy", name="トラゴーディア", t=0, pos=[4, 1], facing="right"
                ),
                dict(op="skill", t=10, name="トラゴーディア", slot=3),
                dict(op="skill", t=79, name="トラゴーディア", slot=3),
            ],
        )
        self.assertEqual(clock(p, 20)["units"]["トラゴーディア"]["sp"], 0)
        self.assertEqual(
            clock(p, 41)["units"]["トラゴーディア"]["ready_if_unchanged"], 80
        )
        self.assertTrue(timeline(p, 79)["errors"])

    def test_regression(self):
        r = report()
        self.assertEqual(r["stone"], dict(matches=50, total=55))
        self.assertEqual(
            r["histories"]["seven23"]["deltas"],
            [dict(key="retreat_decoy", slots=0, dp=5)],
        )
        self.assertFalse(r["histories"]["water8"]["slot_deltas"])
