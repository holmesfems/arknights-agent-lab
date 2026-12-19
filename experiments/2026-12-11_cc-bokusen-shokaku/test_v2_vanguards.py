"""Offline checks against the same Video2 model used for seed sweeps."""
from collections import Counter
from itertools import product
import unittest

from v2_sim import CHIL, SAIL, WANG, Video2, plan, s, simulate
from v2_vanguards import pick_cost
from live155 import dep, ret, skill


class VanguardsTest(unittest.TestCase):
    def test_pick_distribution(self):
        # Exhaust all six possible coin flips, including unused draws.
        weights = Counter()
        for bits in product((0, 1), repeat=6):
            class Rolls:
                random = staticmethod(iter(bits).__next__)
            weights[pick_cost(Rolls)] += .6**sum(bits) * .4**bits.count(0)
        self.assertEqual(set(weights), set(range(4, 11)))
        self.assertAlmostEqual(weights[4], .24**3)
        self.assertAlmostEqual(weights[10], .4**3)
        self.assertAlmostEqual(sum(x*w for x, w in weights.items()), 7.48)

    def test_chil_payment_while_attack_locked_and_seed_replay(self):
        deploy = dep(0, CHIL, 4, 3)
        def picks(events):
            b = simulate(plan(events), seed=108524, end=4)
            self.assertFalse(b.errors)
            self.assertFalse(b.stats[CHIL]["attacks"])
            return [(e["t"], e["amount"]) for e in b.log if e["event"] == "pick"]

        first = picks([deploy])
        self.assertEqual(first, picks([deploy]))
        self.assertEqual([t for t, _ in first], [2])
        self.assertFalse(picks([deploy, ret(1.99, CHIL)]))
        self.assertEqual(picks([deploy, ret(2.1, CHIL)]), first)
        self.assertTrue(simulate(plan([deploy]), end=2.1).units[CHIL]["active"])

    def test_rebate_once_on_paid_deploy_only(self):
        b = Video2(plan())
        b.action(dep(0, SAIL, 3, 2, "down"))
        self.assertEqual(b.price(CHIL), 6)
        b.dp = -6
        b.action(dep(0, CHIL, 4, 3))
        self.assertNotIn(CHIL, b.units)
        self.assertEqual((b.dp, b.price(CHIL)), (-6, 6))
        b.dp = 6
        b.t = .1
        b.advance(.1)
        self.assertEqual(b.units[CHIL]["cost"], 6)
        self.assertEqual(b.dp, 2)  # Y3 returns 2 after paying the reduced price.
        self.assertEqual(b.price(WANG), b.roster_costs[WANG])

    def test_saileach_y3_profile(self):
        b = Video2(plan())
        self.assertEqual(b.plan["modules"][SAIL], "Y")
        normal, active = b.spec[SAIL]
        for profile in (normal, active):
            self.assertEqual(profile["module"], "Y")
            self.assertEqual((profile["hp"], profile["defense"]), (2002, 473))
        self.assertFalse(normal["stealth"])
        self.assertTrue(active["stealth"])
        self.assertEqual(active["block"], 0)

    def test_chil_recharges_after_ten_hits(self):
        b = Video2(plan())
        b.dp = 40
        b.action(dep(0, SAIL, 3, 2, "down"))
        b.action(dep(0, CHIL, 4, 3))
        a = s.DATA["spawns"][3]
        b.spawn(3, a["enemy"], a["route"], wave=True)
        b.enemies[3].update(pos=(6, 3), _wait=60, next=999)
        for frame in range(391):
            b.t = round(frame/30, 7)
            b.advance(1/30 if frame else 0)
            b.engagement()
            if frame == 90:  # S1 ends at 3 s. Shot 1 is still winding up.
                self.assertEqual(b.units[CHIL]["sp"], 0)
        hits = [v["t"] for v in b.log if v.get("source") == CHIL and v["event"] == "hit"]
        self.assertEqual(len(hits), 10)
        self.assertAlmostEqual(hits[-1] - hits[0], 9*24/30)
        self.assertEqual(b.stats[CHIL]["casts"], 2)
        self.assertEqual(sum(e["event"] == "pick" for e in b.log), 2)

    def test_flag_front_and_sides_only(self):
        for facing, dx, dy in (("down",0,1), ("up",0,-1), ("left",-1,0), ("right",1,0)):
            with self.subTest(facing=facing):
                b = Video2(plan())
                b.action(dep(0, SAIL, 3, 2, facing))
                a = s.DATA["spawns"][3]
                u = b.units[SAIL]
                for i, (front, side) in enumerate(((-1,0), (-1,1), (2,1), (0,2), (1,-1), (0,-2))):
                    pos = (3+dx*front-dy*side, 2+dy*front+dx*side)
                    b.spawn(i, a["enemy"], a["route"], wave=True)
                    b.enemies[i].update(pos=pos, air=False, remaining=i)
                for i in (3, 4, 5):
                    self.assertEqual(b.flag_target(u), b.enemies[i]["pos"])
                    b.enemies[i]["air"] = True
                self.assertEqual(b.flag_target(u), u["pos"])

    def test_flag_ground_target_air_splash_and_expiry(self):
        b = Video2(plan())
        b.action(dep(0, SAIL, 3, 2, "down"))
        a = s.DATA["spawns"][3]
        for i, pos in ((3, (3, 3)), (4, (4, 3))):
            b.spawn(i, a["enemy"], a["route"], wave=True)
            b.enemies[i].update(pos=pos, air=i == 4, remaining=5-i, _wait=12)
        u = b.units[SAIL]
        u["sp"] = 20
        dp = b.dp
        b.action(skill(0, SAIL, 3))
        self.assertEqual(b.dp, dp)
        self.assertEqual(u["flag"], (3, 3))  # the closer flier is ineligible
        self.assertEqual(u["p"]["block"], 0)
        for t in (1/30, 2/30, 3/30, 32/30, 33/30, 2, 10):
            dt, b.t = t-b.t, t
            b.advance(dt)
            b.engagement()
            if t == 1/30:
                self.assertEqual(b.dp, dp + 10)
            for e in b.enemies.values():
                if t < 3/30:
                    self.assertNotEqual(e["slow"], .2)
                    self.assertFalse(b.flag_aura(u))
                elif t < 33/30:
                    self.assertTrue(b.flag_aura(u))
                    self.assertEqual(e["slow"], .2)
                    self.assertEqual(e["hp"], e["max_hp"])
                else:
                    expected = (3*u["atk"] - e["defense"]) * s.RULES["physical_taken"] * 1.30
                    self.assertAlmostEqual(e["max_hp"] - e["hp"], expected)
                    self.assertAlmostEqual(e["stun"], 4.6)
        self.assertFalse(u["active"])
        self.assertEqual(u["p"]["block"], 1)
        self.assertEqual(sum(e["event"] == "flag_impact" for e in b.log), 1)


if __name__ == "__main__":
    unittest.main()
