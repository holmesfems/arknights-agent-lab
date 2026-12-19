import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree
from lab import (
    DATA,
    HERE,
    Tracks,
    coverage,
    load,
    read,
    replay,
    snapshot,
    stamps,
    timeline,
    variant,
)
from lab_svg import draw
from lab_team import area


def deploy(t, name, pos, cost=0):
    return dict(op="deploy", t=t, name=name, pos=pos, facing="right", cost=cost)


class LabTests(unittest.TestCase):
    def test_schedule_wait_and_transfer(self):
        tr = Tracks({})
        self.assertEqual(len(tr.events), 57)
        self.assertEqual(tr.at(8, 60), (6, 0))
        self.assertIsNone(tr.at(8, 29))
        self.assertIsNone(tr.at(20, 124))
        self.assertAlmostEqual(tr.at(20, 129)[1], 1.275)
        self.assertIsNone(tr.at(20, tr.ends[20]))
        self.assertEqual(
            [e["t"] for e in tr.events.values() if e["route"] == 0], [5, 14, 23]
        )
        self.assertEqual(len(DATA["routes"]), 36)

    def test_slow_wait_and_cage(self):
        base = Tracks({})
        for t, delay in [(113.75, 0), (120, (126 - 120 - 1 / 0.65) / 2)]:
            tr = Tracks(dict(controls=[dict(id=20, t=t, end=t + 6, factor=0.5)]))
            # Slow entirely during the wait or remaining until the teleport.
            self.assertAlmostEqual(tr.ends[20] - base.ends[20], min(delay, 1 / 0.65))
        tr = Tracks(
            dict(cages=[dict(pos=[9, 0], t=147, skill_end=150, hits=[148, 149, 150])])
        )
        self.assertIn(31, tr.cages[0]["caught"])
        self.assertAlmostEqual(tr.ends[31] - base.ends[31], 3)
        self.assertEqual(tr.at(31, 149), tr.at(31, 147))

    def test_dwell(self):
        tr = Tracks({})
        self.assertAlmostEqual(
            sum(h - lo for _, _, lo, h in tr.dwell(109, 140, [20])), 25.5
        )
        a, b = [coverage(load(k), 102, 117.88, tr, [18, 19]) for k in ("ice", "left")]
        self.assertEqual(a["seconds"]["マントラ"][18], 6.667)
        self.assertEqual(b["seconds"]["マントラ"][18], 5)
        self.assertEqual(a["union"], b["union"])
        self.assertGreater(a["overlap"], b["overlap"])

    def test_contract(self):
        self.assertTrue(
            timeline(dict(events=[deploy(0, "イネス", [4, 0])]), 1)["errors"]
        )
        plan = dict(dp=12, events=[deploy(0, "クロージャ", [2, 3], 14)])
        self.assertEqual(timeline(plan, 8)["dp"], -1)
        plan["events"] += [
            dict(op="retreat", t=10, name="クロージャ", refund=7),
            deploy(15, "クロージャ", [2, 3], 14),
        ]
        self.assertIn("redeploy", timeline(plan, 16)["errors"][0]["reason"])
        plan["events"][-1]["t"] = 133
        self.assertFalse(timeline(plan, 133)["errors"])

    def test_slots_and_healing(self):
        plan = dict(
            events=[
                deploy(0, "Lancet-2", [2, 2]),
                deploy(0, "イネス", [3, 2]),
                deploy(0, "テキサス", [0, 0]),
                deploy(0, "マントラ", [1, 2]),
                deploy(0, "ウァン", [1, 1]),
                deploy(0, "ズィマー", [3, 3]),
                deploy(0, "トラゴーディア", [4, 1]),
            ]
        )
        s = snapshot(plan, 10, Tracks(plan), [])
        self.assertEqual(s["slots_left"], 0)
        self.assertIn("ズィマー", s["units"])
        self.assertEqual(s["errors"][0]["name"], "トラゴーディア")
        self.assertEqual(s["errors"][0]["reason"], "slots")
        self.assertIn("テキサス", s["unhealed"])
        self.assertNotIn("イネス", s["unhealed"])
        self.assertIn((2, 0), area("イネス", (2, 2), "up"))

    def test_replay(self):
        for label in ("ice", "left"):
            s = timeline(load(label), 113.75)
            self.assertFalse(s["errors"])
            self.assertEqual((s["slots_left"], s["dp"]), (0, -2))
        rows = read(HERE / "lab_left_trace.json")
        self.assertIn("error", rows[-1])
        s = timeline(replay(rows, variant(), True), 113.75)
        self.assertEqual(s["units"]["マントラ"]["pos"], (1, 2))

    def test_stamp_and_reinforcement(self):
        p = dict(courier_exits=[70.73], events=[])
        tr = Tracks(p)
        self.assertEqual(tr.events[57]["t"], 70.73)
        self.assertEqual(timeline(p, 71)["dp"], 12 + 17 + 5)
        self.assertIn((6, 0), stamps(p, tr, 60)[-1]["blocked_by_heavy"])

    def test_svg(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "board.svg"
            draw(snapshot(load("ice"), 113, Tracks({}), range(57)), f)
            ElementTree.parse(f)

    def test_actual_redeploy_and_orientation(self):
        tr = Tracks({})
        for k, expected in [("mid-run", 3.333), ("right", 5)]:
            result = coverage(load(k), 152, 163.55, tr, [34])
            self.assertEqual(result["errors"], [])
            self.assertEqual(result["seconds"]["イネス"][34], expected)
        self.assertAlmostEqual(tr.ends[34], 163 + 2 / 3)
        self.assertEqual(variant("right")["steps"][-1]["id"], "sample18")

    def test_swim_and_right_run(self):
        from lab import swim

        tr = Tracks({})
        self.assertEqual(
            [r["exposure"] for r in swim(tr, [30])], [(157.5, (3, 0)), (153.5, (3, 1))]
        )
        p = load("right-run")
        s = timeline(p, 158.31)
        self.assertFalse(s["errors"])
        self.assertEqual(s["units"]["イネス"]["facing"], "right")
        self.assertEqual((s["dp"], s["slots_left"]), (8, 0))

    def test_seven_failures(self):
        for label, key in [
            ("double126", "gap2d"),
            ("auto130", "to5"),
            ("pb145", "to5"),
        ]:
            r = next(r for r in read(HERE / f"lab_{label}.json") if r["id"] == key)
            t = r["game_t"]
            p = dict(
                contract="seven",
                start=t,
                dp=r["cost"],
                events=[dict(t=t, op="device", cost=2)],
            )
            self.assertEqual(bool(timeline(p, t)["errors"]), label != "pb145")
