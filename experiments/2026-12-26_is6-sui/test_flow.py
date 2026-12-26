"""First milestone: no operators, no solved sequence or prior combat recording."""
import unittest
from copy import deepcopy

from field import Field, Flow, Rules, frames, path, footprint


class EnemyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = Field(rules=Rules(fences=False, statue=False))
        cls.run_bare = Flow(cls.raw).run()
        cls.stage = Field()
        cls.passive = Flow(cls.stage).run()

    def test_japanese_layout(self):
        c = self.stage.case
        self.assertEqual(c["starts"], [[0, 4]])
        self.assertEqual(c["goals"], [[7, 0]])
        self.assertEqual([x["pos"] for x in c["fences"]], [[1, 3], [3, 3], [5, 3]])
        self.assertNotIn((6, 4), self.stage.legal["MELEE"])
        self.assertEqual(len(self.stage.legal["RANGED"]), 5)
        self.assertEqual(len(path(c["grid"], (0, 4), (7, 0))), 11)
        self.assertEqual(path(c["grid"], (1, 3), (3, 3)), [(1, 4), (2, 4), (3, 4), (3, 3)])
        with self.assertRaises(ValueError):
            path(c["grid"], (1, 3), (1, 5))

    def test_only_normal_pack(self):
        a = self.stage.spawns
        self.assertEqual([s.route for s in a], [10, 13, 18, 19, 20, 22, 23, 24, 25, 26, 27, 27, 30, 28, 28, 29, 29])
        self.assertEqual([s.at//30 for s in a], [0]*8 + [10, 20, 30, 31, 50, 70, 71, 90, 91])
        self.assertEqual(self.stage.case["groups"], ["copper_d", "normal"])
        self.assertEqual(self.stage.case["enemies"][a[1].key]["override"], {"atk":400, "magicResistance":40})
        self.assertEqual(self.run_bare["pending"], [15, 16])
        self.assertFalse(self.run_bare["win"])

    def test_walk_and_wait(self):
        r = self.raw.rail[10]
        self.assertFalse(r[599].moving)
        self.assertTrue(r[600].moving)
        self.assertFalse(r[720].moving)
        self.assertEqual(r[720].tile, (1, 3))
        self.assertTrue(r[1020].moving)
        self.assertEqual(len(r), frames(20+10+30+30+(1+4+4+7)/.25))
        self.assertEqual(len(self.raw.rail[25]), frames(11/.5))

    def test_resolution_and_life(self):
        # Diagnostic high-life copy only, so the last wave can be checked after 17 leaks.
        example = Flow(self.raw)
        example.original = example.life = 100
        r = example.run()
        self.assertEqual((r["waves"], r["spawned"], r["life"], r["kills"]), (3, 17, 83, 0))
        self.assertEqual(r["F"], frames(154))
        self.assertEqual(r["leaks"][-1]["pos"], (7, 0))
        self.assertEqual(r["leaks"][-1]["hp"], 15400)
        self.assertEqual(self.passive["hp_loss"], 10)
        self.assertEqual(self.passive["loss"], 12)
        self.assertEqual(self.passive["reason"], "lost")

    def test_dynamic_summon_and_fence(self):
        r = self.passive
        self.assertEqual(r["extra"], 4)
        self.assertEqual([e["F"] for e in r["trace"] if e.get("route") == -1 and e["event"] == "spawn"],
                         [frames(t) for t in (25, 50, 75, 100)])
        self.assertGreaterEqual(r["peaks"]["fence3"], 3)
        self.assertEqual(r["leaks"][0]["F"], frames(32))
        self.assertEqual(r["leaks"][0]["route"], 25)
        self.assertEqual(r["leaks"][0]["hp"], 1085)
        self.assertGreater(r["leaks"][0]["F"], self.run_bare["leaks"][0]["F"])

    def test_wave_gate_and_timeout(self):
        mid = Flow(self.raw).run(until=8)
        self.assertEqual(mid["waves"], 1)
        self.assertEqual(len(mid["left"]), 8)
        self.assertEqual(len(mid["pending"]), 9)
        self.assertEqual(mid["reason"], "timeout")
        self.assertFalse(mid["win"])
        c = deepcopy(self.raw.case)
        c["waves"][0]["pre"] = 1
        c["waves"][0]["post"] = .5
        f = Field(c, self.raw.rules)
        self.assertEqual(Flow(f).run(until=1.4)["spawned"], 0)
        self.assertEqual(Flow(f).run(until=1.5)["spawned"], 8)

    def test_orientation(self):
        self.assertEqual(footprint((1, 1), "up", [(1, 0), (0, 1)]), {(1, 0), (0, 1)})
        self.assertEqual(footprint((2, 1), "left", [(1, 0)]), {(1, 1)})


if __name__ == "__main__":
    unittest.main()
