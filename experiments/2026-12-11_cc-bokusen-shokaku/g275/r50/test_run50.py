"""Use a separate interpreter to import the Run 50 parent."""
import unittest
from model import inputs, Ledger, Revised, TRAG, HOS, DATA, EY, MANTRA, KEY, COURIER
from reduce import remove
from study import assess

class TestRun50(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = Revised(dict(inputs(),seed=27597))
        cls.r = cls.b.run(330,[192.3,200,300])

    def test_legacy(self):
        r=assess("A",16)
        self.assertEqual((r["strict"],r["finish"]),("VICTORY",309))

    def test_fortune_controls(self):
        activation=[(e["t"],e["pos"]) for e in self.r["stage_events"] if e["op"]=="fortune"]
        self.assertIn((180.3,(6,0)),activation)
        self.assertIn((300.3,(0,5)),activation)
        self.assertNotIn((300.3,(6,0)),activation)
        self.assertTrue(any(e["event"]=="fall" and e["t"]==302.3 for e in self.b.log))
        self.assertFalse(any(e["event"]=="income" and e.get("amount")==5 and e["t"]>300 for e in self.b.log))

    def test_same_capture_different_classification(self):
        b=type("Neutral",(Revised,),dict(cage_ally=False))(dict(inputs(),seed=27597))
        b.run(330)
        self.assertEqual(self.b.stamps[-1]["cages"],b.stamps[-1]["cages"])
        self.assertIn(b.cage_name((6,0)),b.stamps[-1]["cages"])
        self.assertEqual(b.dp-self.b.dp,5)
        self.assertTrue(any(e["name"]=="浪裏玄跳" for e in b.enemies.values()))

    def test_delayed_cage(self):
        b=Revised(dict(inputs(),seed=2065))
        b.run(330)
        self.assertNotIn(b.cage_name((6,0)),b.stamps[-1]["cages"])
        self.assertTrue(any(e["event"]=="capture" and e["name"]==b.cage_name((6,0)) and e["t"]>300 for e in b.log))
        self.assertTrue(any(e["event"]=="income" and e.get("amount")==5 and e["t"]>300 for e in b.log))

    def test_coin_guard(self):
        # Probe initial cancellation, two double shots, and expiry independently.
        b=Revised(dict(inputs(),seed=2065))
        r=b.run(200,[192.3])
        source=next(e["id"] for e in b.log if e["event"]=="spawn" and e["name"]=="旺財"
                    and e["t"]==184 and e["pos"]==(10,2))
        self.assertTrue(any(e["event"]=="cancel" and e.get("id")==source for e in b.log))
        shots=[e for e in b.log if e["event"]=="coin" and e["id"]==source]
        self.assertEqual([e["left"] for e in shots],[1,1,0,0])
        guards=[e for e in b.log if e["event"]=="guard" and e["source"]==source]
        self.assertEqual([e["amount"] for e in guards],[4754,5296]*2)
        self.assertGreaterEqual(r["frames"][0]["units"][TRAG]["hp"],1)
        self.assertLess(r["frames"][0]["units"][HOS]["hp"],0)
        self.assertNotIn(HOS,b.units)

    def test_end_rule(self):
        self.assertEqual((self.r["outcome"],len(self.b.actions),self.b.kills,self.b.life),("VICTORY",71,57,1))
        b=Revised(inputs())
        b.kills=len(DATA["spawns"])
        b.enemies[57]=dict(name="操戈")
        self.assertTrue(b.goal())
        b.enemies[58]=dict(name="浪裏玄跳",hidden=True)
        self.assertTrue(b.goal())
        b.wait_for_extra_fish=True
        self.assertFalse(b.goal())
        b.wait_for_extra_fish=False
        b.life=0
        self.assertFalse(b.goal())

    def test_leak_before_clear(self):
        for kind in ("浪裏玄跳","操戈"):
            b=Revised(inputs())
            b.spawn(57,KEY[kind],dict(start=(3,5),mode="WALK",end=(3,5),steps=[]))
            b.t=.1
            b.advance(.1)
            self.assertEqual((b.life,b.leaks[0]["name"]),(0,kind))

    def test_remove_bench(self):
        b=Revised(remove(EY))
        self.assertNotIn(EY,b.spec)
        self.assertAlmostEqual(b.buff[MANTRA],.08)

    def test_atomic_prefix(self):
        # Posit a legal late command, never accept an error before victory.
        p=inputs()
        p["events"].append(dict(t=320,op="retreat",name=TRAG))
        r=assess("C",27597,p=p)
        self.assertEqual((r["strict"],r["prefix"],r["executed"]),("INVALID","VICTORY",71))
        p["events"][0]["cost"]+=1
        self.assertEqual(assess("C",27597,p=p)["prefix"],"INVALID")

if __name__=="__main__":
    unittest.main()

