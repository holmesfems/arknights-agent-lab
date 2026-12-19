"""Offline tests. Run from this directory with the 920 work path on PYTHONPATH."""
import unittest

from v2_sim import TRAG, WANG, Video2, plan
from battle import DATA
from v2_stones import talent_target


def enemy(b, pos, number=100):
    row = DATA["spawns"][3]
    b.spawn(number, row["enemy"], row["route"])
    target = b.enemies[number]
    target.update(pos=pos, hp=100000, res=60)
    return target


def deploy(b, name, pos):
    b.dp = 99
    b.action(dict(t=0, op="deploy", name=name, pos=pos, facing="right"))
    return b.units[name]


def stone(b, pos, **kwargs):
    b.action(dict(t=b.t, op="device", pos=pos, value="Stone", **kwargs))


class WangTests(unittest.TestCase):
    def test_stock_and_module(self):
        for module, cost, count, atk, price in [("", 12, 6, 669, 3), ("X", 11, 7, 756, 2)]:
            with self.subTest(module=module):
                p = plan()
                p["modules"][WANG] = module
                b = Video2(p)
                self.assertEqual(b.price(WANG), cost)
                unit = deploy(b, WANG, (2, 2))
                self.assertEqual(unit["atk"], atk/2)
                self.assertEqual(b.stock, count)
                b.dp = price
                stone(b, (7, 1), cost=price)
                self.assertEqual((b.dp, b.stock), (0, count-1))
                b.t = 15
                b.advance(15)
                self.assertEqual(b.stock, count+1)
                b.t = 30
                b.advance(15)
                self.assertEqual(b.stock, count+1)

    def test_occupancy_cooldown_and_early_removal(self):
        b = Video2(plan())
        deploy(b, WANG, (2, 2))
        e = enemy(b, (7, 1))
        with self.assertRaisesRegex(ValueError, "enemy on stone tile"):
            stone(b, (7, 1))
        self.assertEqual(b.stock, 7)
        e["air"] = True
        stone(b, (7, 1))
        b.action(dict(t=0, op="device", value="RemoveStone", pos=(7, 1)))
        b.t = 3.99
        b.engagement()
        self.assertFalse(b.stones)
        with self.assertRaisesRegex(ValueError, "stone unavailable"):
            stone(b, (7, 1))
        b.t = 4
        stone(b, (7, 1))
        self.assertEqual(b.stock, 5)

    def test_terrain_and_enemy_priority(self):
        self.assertEqual(talent_target((7, 1), set(), set()), (7, 0))
        self.assertEqual(talent_target((7, 1), set(), set(), ground_first=False), (8, 1))
        self.assertEqual(talent_target((9, 4), set(), {(8, 4), (9, 3)}), (8, 4))
        self.assertEqual(talent_target((7, 1), set(), {(6, 1)}), (6, 1))
        self.assertEqual(talent_target((7, 0), set(), {(6, 0), (8, 0)}), (8, 0))

    def test_arming_line_and_consumption(self):
        b = Video2(plan())
        deploy(b, WANG, (2, 2))
        stone(b, (7, 1))
        b.t = 6/30
        b.engagement()
        self.assertEqual(b.stones, {(7, 1): {}})
        first = enemy(b, (7, 0))
        third = enemy(b, (7, 3), 101)
        fourth = enemy(b, (7, 4), 102)
        side = enemy(b, (6, 0), 103)
        b.t = 7/30
        b.engagement()
        self.assertEqual(b.stones, {(7, 1): {1: 2}, (7, 0): {1: 2}})
        b.t = 41/30
        b.engagement()
        self.assertEqual(first["hp"], 100000)
        b.t = 42/30
        b.engagement()
        damage = 378 * 5.8 * 1.30 * (1 - (60 - 26)/100) * .4
        for e in (first, third):
            self.assertAlmostEqual(100000 - e["hp"], damage)
            self.assertEqual(e["stone_slows"], [b.t+6])
        self.assertEqual([fourth["hp"], side["hp"]], [100000, 100000])
        self.assertEqual(b.stones, {(7, 1): {1: 2}})
        first["pos"] = (7, 1)
        b.t = 44/30
        b.engagement()
        self.assertFalse(b.stones)
        self.assertAlmostEqual(100000 - first["hp"], 2*damage)
        self.assertAlmostEqual(100000 - fourth["hp"], damage)


class CageTests(unittest.TestCase):
    def test_cage_and_talent_order(self):
        q = (7, 0)
        for hand in (True, False):
            p = plan()
            p["model"] = dict(cage_over_auto=True)
            b = Video2(p)
            tr = deploy(b, TRAG, (5, 2))
            deploy(b, WANG, (2, 2))
            b._place_stone(q, 0, manual=hand)
            e = enemy(b, q)
            b.cage(q, tr, e)
            self.assertEqual(q in b.stones, hand)
            self.assertEqual(q in b.placed, hand)
            self.assertEqual(b.cage_name(q) in b.units, not hand)
            if not hand:
                stone(b, (7, 1))
                b.t = 7/30
                b.engagement()
                self.assertNotIn(q, b.stones)
                self.assertEqual(len(b.stones), 2)

    def test_s3_burst_and_prisoner_attacks(self):
        b = Video2(plan())
        tr = deploy(b, TRAG, (5, 2))
        b.t = 10
        b.advance(10)
        b.action(dict(t=10, op="skill", slot=3, name=TRAG))
        self.assertAlmostEqual(tr["atk"], 595*2.25/2)
        with self.assertRaisesRegex(ValueError, "requires Tragodia S2"):
            b.action(dict(t=10, op="device", value="Cat", pos=(7, 2)))
        e = enemy(b, (7, 2))
        e["nerve"] = 900
        b.attack(tr)
        self.assertAlmostEqual(b.windups[-1][0], 10 + 6/30)
        b.t = 10.2
        b.land()
        name = b.cage_name((7, 2))
        self.assertEqual(e["block"], name)
        cage = b.units[name]
        self.assertEqual(cage["hp"], 2)
        b.wound(999, cage, 1000, "physical")
        for remaining in (1, 0):
            b.wound(e["id"], cage, 1000, "physical")
            self.assertEqual(cage["hp"], remaining)
        self.assertNotIn(name, b.units)
        self.assertIsNone(e["block"])


if __name__ == "__main__":
    unittest.main()
