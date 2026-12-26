"""Offline controls for the post-battle interpretation, without changing the first budget."""
from random import Random
import unittest

from combat import as_action
from controls import Unfocused, effective_key, flags
from diagnose import AFTER, FIRST
from extract import load
from field import DIRECTIONS, Field
from study import SEEDS, BUDGET


class ControlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = Field()
        cls.report = load(AFTER / "controls.json")
        cls.primary = load(FIRST / "comparison.json")
        cls.pair = tuple(map(as_action, load(FIRST / "winner.json")["best"]["actions"]))

    def test_masks_preserve_directional_changes(self):
        one, two = self.pair
        key = lambda x: effective_key(self.b, (x,))
        self.assertEqual(len({key(one._replace(facing=f)) for f in DIRECTIONS}), 1)
        self.assertEqual(len({key(two._replace(facing=f)) for f in DIRECTIONS}), 4)
        self.assertNotEqual(key(one), key(one._replace(f=one.f+1)))
        self.assertNotEqual(key(one), key(one._replace(pos=(one.pos[0], one.pos[1]+1))))

    def test_control_ignores_incident(self):
        pool = Unfocused(self.b)
        parent = pool.greedy()
        incident = self.primary["rows"][0]["best"]["first_issue"]
        for op in ("position", "order", "reduce", "replace", "time", "add", "aim", "withdraw"):
            with self.subTest(op=op):
                empty = pool.repair(Random(137), parent, {}, op)
                actual = pool.repair(Random(137), parent, {"deaths":[incident],"leaks":[]}, op)
                self.assertEqual(actual, empty)

    def test_greedy_penalty_isolated(self):
        data = flags(self.primary["rows"][0]["best"])
        self.assertTrue(data["clean"])
        self.assertTrue(data["early_invalid"])
        self.assertTrue(data["stable_except_early"])
        self.assertFalse(data["stable"])

    def test_reconcile_arms(self):
        report = self.report
        self.assertEqual(report["run_id"], self.b.case["run_id"])
        self.assertEqual(report["battle_id"], self.b.case["battle_id"])
        self.assertEqual(report["simulations_per_arm"], len(SEEDS)*BUDGET*5)
        self.assertEqual(set(report["arms"]), {"greedy", "local", "unfocused", "random"})
        for name, arm in report["arms"].items():
            with self.subTest(name=name):
                if name != "unfocused":
                    initial = self.primary["stats"][name]
                    for before, now in [("unique","n"),("unique_win","win"),("unique_clean","clean"),
                                        ("unique_stable","stable")]:
                        self.assertEqual(initial[before],arm["by_plan"][now])
                self.assertEqual([row["seed"] for row in arm["by_seed"]],
                                 [None] if name == "greedy" else list(SEEDS))
                for row in arm["by_seed"]:
                    self.assertEqual(row["tally"]["n"], 1 if name=="greedy" else BUDGET)
                for key in arm["by_plan"]:
                    self.assertLessEqual(arm["by_mask"][key],arm["by_plan"][key])
                for data in (arm["by_plan"], arm["by_mask"]):
                    self.assertLessEqual(data["stable_no_death"], data["stable"])
                    self.assertLessEqual(data["stable"], data["stable_except_early"])
                    self.assertLessEqual(data["stable_scaled_clean"], data["scaled_clean"])
                    self.assertLessEqual(data["scaled_win"]+data["scaled_timeout"]+data["scaled_invalid"],data["n"])


if __name__ == "__main__":
    unittest.main()
