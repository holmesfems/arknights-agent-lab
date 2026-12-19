"""Mechanistic checks using only the development set and isolated fixtures."""
import unittest

from battle import Battle, WANG, load, simulate
from battle_stage import shortcuts


def development(**changes):
    options = dict(ground_shortcuts=True, gate_delay=.3, vanguard_additive=False,
                   stone_layers=2, paired_slow=1, stone_delay=1.25,
                   delay=.5, reset_on_skill=True, reach=.2)
    options.update(changes)
    return dict(load("D02"), model=options)


class Opening(unittest.TestCase):
    def test_turn_requires_both_clear_corners(self):
        path = ((4, 3), (3, 3), (3, 2))
        self.assertEqual(shortcuts(path, frozenset()), (path[0], path[-1]))
        self.assertEqual(shortcuts(path, frozenset({(4, 2)})), path)
        impassable = ((5, 3), (4, 3), (4, 2))
        self.assertEqual(shortcuts(impassable, frozenset()), impassable)

    def test_first_death_requires_a_printable_cell(self):
        for hz in (5, 10, 20, 30):
            with self.subTest(hz=hz):
                r = simulate(development(), 21, True, [19.9, 20], hz)
                first = next(e for e in r["log"] if e["event"] == "kill")
                self.assertEqual((first["source"], first["t"]), ("印字", 20))
                self.assertGreater(r["frames"][0]["enemies"]["3"]["hp"], 1000)
                self.assertEqual(r["frames"][1]["enemies"]["4"]["hp"], 3500)
        no_turn = simulate(development(ground_shortcuts=False), 20, True)
        self.assertEqual(no_turn["metrics"]["kills"], 0)

    def test_gate_wait_excludes_second_from_stamp(self):
        r = simulate(development(gate_delay=0), 20, True)
        self.assertEqual(r["frames"][-1]["enemies"]["4"]["hp"], 500)

    def test_arming_and_stack_duration(self):
        b = Battle(development(), True)
        b.run(22, [21], 10)
        self.assertEqual(b.frames[0]["enemies"]["0"]["hp"], 9000)
        self.assertEqual(len(b.enemies[0]["stone_slows"]), 4)
        impacts = [e for e in b.log if e["event"] == "stone"]
        self.assertEqual(len(impacts), 2)
        for hit in impacts:
            trigger = next(e for e in b.log if e["event"] == "stone_trigger"
                           and e["pos"] == hit["pos"])
            self.assertAlmostEqual(hit["t"] - trigger["t"], 1.25, delta=.101)
            self.assertIn(hit["t"] + 6, b.enemies[0]["stone_slows"])

    def test_remove_cancels_pending_stone(self):
        b = Battle(development(), True)
        b.run(21, [], 10)
        self.assertEqual(len(b.stone_due), 2)
        b.remove(WANG, "retreat")
        self.assertFalse(b.stone_due)
        self.assertFalse(b.stones)

    def test_stack_sensitivity(self):
        def kills(layers):
            r = simulate(development(stone_layers=layers), 43, True)
            return sum(e["event"] == "kill" and e["source"] == WANG for e in r["log"])
        self.assertEqual(kills(2), 3)
        self.assertLess(kills(1), 3)


if __name__ == "__main__":
    unittest.main()
