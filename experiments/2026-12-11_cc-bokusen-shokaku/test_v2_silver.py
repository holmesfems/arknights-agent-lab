"""Offline checks of the reference 2 opening and SilverAsh S3."""
import unittest

from v2_sim import CLOSURE, INES, MANTRA, SAIL, SILVER, T, TRAG, Video2, plan, simulate


def deploy(t, name, x, y, facing="right"):
    return dict(t=t, op="deploy", name=name, pos=[x, y], facing=facing)


OPENING = (
    deploy(.1, CLOSURE, 2, 1),
    dict(t=.1, op="device", value="Center", pos=[4, 2]),
    dict(t=.1, op="skill", name=CLOSURE, slot=2),
    deploy(.3, SILVER, 3, 1, "down"),
    deploy(.4, INES, 9, 3, "down"),
    dict(t=.5, op="skill", name=SILVER, slot=3),
    deploy(.9, T, 4, 3),
    dict(t=1, op="skill", name=T, slot=2),
    dict(t=1.5, op="retreat", name=T),
)


class SilverTest(unittest.TestCase):
    def test_video_swap_and_redeployment(self):
        b = simulate(plan(OPENING), end=2.5)
        self.assertEqual(b.errors, [])
        self.assertEqual(b.actions[6]["before"]["dp"], 10)
        self.assertEqual(b.actions[6]["after"]["dp"], -6)
        self.assertEqual(b.actions[6]["after"]["sp"][T], 40)
        self.assertEqual(b.actions[8]["before"]["dp"], 13)
        self.assertEqual(b.ready[T], 85.5)  # 1.5 + 60 x 1.75 x 0.8
        self.assertEqual((b.price(T), b.price(MANTRA), b.price(TRAG)), (16, 11, 28))
        self.assertIn(MANTRA, b.stock_sp)
        self.assertIn(T, b.stock_sp)
        b.action(deploy(b.t, MANTRA, 6, 2))
        self.assertEqual(b.units[MANTRA]["cost"], 11)
        self.assertEqual(b.price(MANTRA), 30)
        b.dp, b.t = 50, b.ready[T]
        b.action(deploy(b.t, T, 4, 3))
        self.assertEqual(b.units[T]["cost"], 16)
        self.assertEqual(b.price(T), 22)
        self.assertEqual(Video2(plan()).price(T), 7)  # no global swap

    def test_s3_income_and_single_swap(self):
        b = simulate(plan(OPENING[:6]), end=.8)
        self.assertEqual(b.dp, 10)  # 1 + 9
        u = b.units[SILVER]
        self.assertEqual(u["end"], 48.5)
        for i in range(1, 49):
            b.t = .5 + i
            b.advance(1)
            self.assertEqual(u["paid"], i // 2)
        self.assertFalse(u["active"])
        b.cast(u)
        self.assertEqual(sum(r["event"] == "silver_swap" for r in b.log), 1)

    def test_s3_swept_line_and_fragility_expiry(self):
        b = simulate(plan(OPENING[:6]), end=2.5)
        # Three aerial enemies are in range. Only two are on the shot line.
        for i, pos in enumerate(((3, 2), (3, 4), (4, 2))):
            b.enemies[i].update(pos=pos, _rank_distance=i)
        b.attack(b.units[SILVER])
        for frame in range(25):
            b.t = 2.5 + frame / 30
            b.land()
        self.assertEqual([r["target"] for r in b.log if r.get("source") == SILVER
                          and r["event"] == "hit"], [0, 1])
        enemy = b.enemies[0]
        hp = enemy["hp"]
        b.hit("test", enemy, 100, "true")
        self.assertAlmostEqual(hp - enemy["hp"], 130)
        b.t = enemy["silver_weak_until"]
        b.hit("test", enemy, 100, "true")
        self.assertAlmostEqual(hp - enemy["hp"], 230)

    def test_flag_and_silver_fragility_do_not_stack(self):
        b = simulate(plan(OPENING[:6]), end=2.5)
        b.action(deploy(b.t, SAIL, 3, 2, "down"))
        self.assertEqual(b.units[SAIL]["sp"], 19)
        b.t += 1
        b.advance(1)
        b.action(dict(t=b.t, op="skill", name=SAIL, slot=3))
        b.t += 3/30
        enemy = b.enemies[0]
        enemy.update(pos=b.units[SAIL]["flag"], silver_weak_until=b.t + 2)
        hp = enemy["hp"]
        b.hit("test", enemy, 100, "true")
        self.assertAlmostEqual(hp - enemy["hp"], 130)
        self.assertEqual(enemy["fragile"], 0)

    def test_trait_doubles_at_fifteen_seconds(self):
        b = simulate(plan(OPENING[:6]), end=2.5)
        u = b.units[SILVER]
        for age, defense in ((14.99, 542), (15, 622), (16, 622)):
            b.t = u["deployed"] + age
            b.wound("test", u, 1000, "physical")
            self.assertAlmostEqual(b.log[-1]["armor"], defense * 1.6)  # Center


if __name__ == "__main__":
    unittest.main()
