"""Regression checks for stage mechanics, no device data or external services."""
import unittest
from math import ceil

from battle_stage import Stage, BOARD, DATA, COURIER, FISH, HEAVY, SOLDIER, THIEF
from lab_routes import Tracks


def unit(stage, name=FISH, i=0, route=20):
    e = dict(name=name, id=i, route=route, atk=900, defense=560, res=5)
    stage.start(e)
    return e


def run(stage, e, frames, offset=0, fps=30):
    for n in range(1, frames + 1):
        if stage.move(e, offset+n/fps, 1/fps, 1):
            return offset+n/fps
    return None


class StageTest(unittest.TestCase):
    def test_57_nominal_arrivals(self):
        old = Tracks({})
        for i, v in enumerate(DATA["spawns"]):
            s = Stage(dict(swim=False, glyphs=[dict(pos=p, value="Empty") for p in BOARD.glyphs]))
            e = unit(s, DATA["enemies"][v["enemy"]]["name"], i, v["route"])
            end = old.ends[i] - v["t"]
            self.assertAlmostEqual(run(s, e, ceil(end*10)+1, fps=10), end, delta=.101, msg=i)

    def test_block_and_slow(self):
        s = Stage()
        e = unit(s, HEAVY, route=10)
        s.move(e, 2, 2, 0)
        self.assertEqual(e["pos"], (10, 0))
        s.move(e, 4, 2, .5)
        self.assertAlmostEqual(e["pos"][0], 9.65)
        s.move(e, 15, 11, 1)
        s.move(e, 95, 80, 0)
        s.move(e, 96, 1, 1)
        self.assertLess(e["pos"][0], 6)

    def test_contention_and_dive_timing(self):
        s = Stage()
        a, b = unit(s, i=101), unit(s, i=77)
        for frame in range(1, 241):
            for e in (a, b):
                s.move(e, frame/30, 1/30, 1)
        self.assertTrue(a["hidden"])
        self.assertFalse(b["hidden"])
        self.assertEqual(s.glyphs[4, 3], "Fish")
        self.assertFalse(s.device((4, 3), "Knife"))
        self.assertAlmostEqual(run(s, a, 900, 8), 26.83333, delta=.05)
        self.assertFalse(a["hidden"])
        self.assertEqual(s.swimmers, {})

    def test_both_entry_routes(self):
        s = Stage()
        a = unit(s, i=88, route=22)
        self.assertAlmostEqual(run(s, a, 600), 13.167, delta=.05)
        self.assertEqual(s.events[0]["pos"], (6, 0))
        self.assertEqual(s.events[1]["pos"], (5, 0))

    def test_opposing_hypotheses(self):
        for rule in ("reachable", "surface"):
            s = Stage(dict(swim_rule=rule, glyphs=[dict(pos=[3,1], value="Fortune")]))
            a = unit(s)
            arrival = run(s, a, 900)
            if rule == "reachable":
                self.assertIsNone(arrival)
                self.assertTrue(a["hidden"])
                self.assertIn("swim_wait", [ev["op"] for ev in s.events])
            else:
                self.assertAlmostEqual(arrival, 24.5, delta=.05)

    def test_stamp_heavy_and_print(self):
        s = Stage()
        a, b = unit(s), unit(s, HEAVY, 1, 3)
        run(s, a, 600)
        b["pos"] = (5, 3)
        taking = s.tick(20, [a,b], [])
        self.assertEqual(taking, [dict(op="damage", id=1, amount=600)])
        s.tick(20.3, [a,b], [])
        self.assertTrue(a["hidden"])
        s = Stage()
        a = unit(s)
        run(s, a, 600)
        s.tick(20, [a], [])
        self.assertIn(dict(op="stun", id=0, amount=5), s.tick(20.3, [a], []))
        self.assertFalse(a["hidden"])
        self.assertAlmostEqual(a["_lock"], 60.3)

    def test_courier_and_blocker(self):
        s = Stage()
        center = dict(name="center", pos=(2,0))
        self.assertIn(dict(op="damage", name="center", amount=1000), s.tick(20, [], [center]))
        first = s.tick(20.3, [], [center])
        self.assertFalse(any(v.get("enemy") == "enemy_3012_tjgcb" for v in first))
        s.tick(60, [], [center])
        second = s.tick(60.3, [], [])
        op, = [v for v in second if v.get("enemy") == "enemy_3012_tjgcb"]
        e = unit(s, COURIER, route=op["route"])
        self.assertAlmostEqual(run(s, e, 330), 10)
        self.assertEqual(s.exit(e), [dict(op="dp", amount=5),
                                     dict(op="spawn", enemy="enemy_10168_tjgly", route=20)])

    def test_knife_and_live_reroute(self):
        s = Stage(dict(swim=False))
        self.assertFalse(s.device((6,0), "Highland"))
        self.assertTrue(s.device((0,4), "Knife"))
        self.assertFalse(s.device((6,0), "Highland", .8))
        self.assertIn(dict(op="retreat", name="aside"),
                      s.tick(1, [], [dict(name="aside", pos=(0,3))]))
        self.assertFalse(s.device((6,0), "Fortune"))
        self.assertTrue(s.device((6,0), "Highland"))
        e = unit(s, route=22)
        run(s, e, 60)
        short = e["remaining"]
        s.tick(20, [e], [])
        s.tick(20.3, [e], [])
        self.assertIn((6,0), s.walls)
        s.move(e, 20.4, .1, 1)
        self.assertGreater(e["remaining"], short)
        self.assertTrue(s.device((6,0), "刀"))
        self.assertIn(dict(op="retreat", name="hill"),
                      s.tick(21.4, [e], [dict(name="hill", pos=(6,0))]))
        self.assertNotIn((6,0), s.walls)

    def test_steal_and_staggered_absorption(self):
        s = Stage(dict(glyphs=[dict(pos=[9,4], value="Camp")]))
        e = unit(s, THIEF, route=8)
        run(s, e, 35*30)
        self.assertTrue(e["stealing"])
        self.assertFalse(e["stolen"])
        run(s, e, 5*30, 35)
        self.assertTrue(e["stolen"])
        self.assertEqual(s.glyphs[9,4], "Empty")
        s = Stage()
        s.tick(20, [], [])
        self.assertEqual(sum(v["enemy"] == "enemy_10164_tjgxb" for v in s.tick(20.3, [], [])), 1)
        self.assertEqual(len(s.tick(20.6, [], [])), 1)
        target = unit(s, HEAVY)
        soldiers = [unit(s, SOLDIER, n+1) for n in range(4)]
        self.assertEqual(len(s.tick(21, [*soldiers, target], [])), 3)
        self.assertEqual(target["stacks"], 3)
        self.assertEqual(target["atk"], 1710)


if __name__ == "__main__":
    unittest.main()
