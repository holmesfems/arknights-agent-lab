import unittest

from combat import Action, Combat, damage, price, skill_delay
from field import Field, Rules, frames


class CombatTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = Field()
        cls.u = cls.b.case["units"]

    def test_illegal_and_cost(self):
        for name, pos, f in [("グム", (6,4), 240), ("グム", (2,2), 300), ("グム", (2,4), 179),
                             ("ヴァーミル", (2,4), 180)]:
            result = Combat(self.b, [Action(f, "deploy", name, pos, "left")]).run()
            self.assertEqual(result["reason"], "invalid")
            self.assertFalse(result["win"])
        c = Combat(self.b, [Action(180, "deploy", "グム", (2, 4), "left")], samples=[179,180])
        f1, f2 = c.run(6)["frames"]
        self.assertLess(f1["dp"], 16)
        self.assertEqual((f2["dp"], f2["slots"]), (0,7))

    def test_retreat_refund_cooldown(self):
        name = "予備隊員-近距離"
        a = [Action(0, "deploy", name, (2,4), "left"), Action(30, "retreat", name)]
        r = Combat(self.b, a + [a[0]._replace(f=frames(70))], samples=[30]).run()
        self.assertEqual(r["frames"][0]["dp"], 6)
        self.assertTrue(r["errors"])
        self.assertFalse(Combat(self.b, a + [a[0]._replace(f=frames(71))]).run()["errors"])
        self.assertEqual([price(self.u[name], n) for n in range(4)], [10,15,20,20])

    def test_physical_and_arts(self):
        self.assertEqual(damage(500,"physical",800,30), 25)
        self.assertEqual(damage(500,"physical",230,40), 270)
        self.assertEqual(damage(500,"arts",230,40), 300)
        self.assertEqual(damage(500,"arts",0,100), 25)

    def test_manual_ready_cooldown_two_targets(self):
        b = self.b
        n = "ヴァーミル"
        f = skill_delay(self.u[n])
        self.assertEqual(f, 470)
        a = [Action(0,"deploy",n,(4,2),"right"), Action(f,"skill",n)]
        self.assertTrue(Combat(b, a[:1]+[a[1]._replace(f=f-1)]).run()["errors"])
        r = Combat(b, a, samples=[f,f+510,f+510+627]).run()
        self.assertFalse(r["errors"])
        one, two, three = (p["units"][n] for p in r["frames"])
        self.assertTrue(one["active"])
        self.assertFalse(two["active"])
        self.assertAlmostEqual(two["sp"], 0)
        self.assertGreaterEqual(three["sp"],24)

    def test_death_and_block_release(self):
        c = Combat(self.b, [Action(0,"deploy","予備隊員-近距離",(1,4),"right")])
        r = c.run()
        self.assertEqual(r["deaths"][0]["enemy"], 0)
        self.assertNotIn((1,4), c.defenders)
        self.assertTrue(all(e.block is None or e.block.name != "予備隊員-近距離" for e in c.live.values()))

    def test_automatic_skills_and_healing(self):
        a = [Action(180,"deploy","グム",(4,4),"left"),
             Action(750,"deploy","エイヤフィヤトラ",(2,2),"right")]
        r = Combat(self.b, a).run()
        self.assertTrue(any(x.get("effect")=="ignition" for x in r["trace"]))
        self.assertTrue(any(x["event"]=="heal" and x["name"]=="グム" for x in r["trace"]))
        self.assertTrue(all(x["used"]<=3 for x in r["trace"] if x.get("name")=="グム" and x["event"]=="block"))

    def test_nonterminal_and_late_actions(self):
        a = [Action(0,"deploy","ヴァーミル",(2,2),"right")]
        r = Combat(self.b, a).run(until=5)
        self.assertFalse(r["win"])
        self.assertTrue(r["pending"])
        self.assertEqual(r["reason"],"timeout")


if __name__ == "__main__":
    unittest.main()
