"""Regression checks for the development example, not a held-out forecast."""
import unittest
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from contact import Contact, assess, inputs


class ContactTest(unittest.TestCase):
    def test_win_and_full_log(self):
        p=dict(inputs(),seed=16)
        b=Contact(p)
        r=b.run(330)
        self.assertEqual(len(p["events"]),71)
        self.assertEqual((r["outcome"],r["complete"],r["valid"]),("VICTORY",True,True))
        self.assertFalse(r["errors"])
        self.assertEqual((b.life,b.kills,b.finish),(1,57,309.0))
        self.assertEqual(sum(e["name"]=="操戈" for e in b.enemies.values()),7)
        self.assertEqual(sum(e["name"]=="浪裏玄跳" for e in b.enemies.values()),1)
        self.assertTrue(all(i>=57 for i in b.enemies))

    def test_adjacent_heavy(self):
        on=assess(16,detail=True)
        off=assess(16,dict(suppress_touch=False),detail=True)
        for s,state in ((on,True),(off,False)):
            printed=next(x for x in s["prints"] if x["t"]==260.3)
            self.assertEqual((6,0) in printed["blocked"],state)
            self.assertEqual(any(x["t"]==266.3 and x["event"]=="income" for x in s["timing"]),not state)
        self.assertEqual(off["strict"],"INVALID")
        self.assertEqual(off["prefix"],"VICTORY")
        self.assertEqual(off["skipped"],1)

    def test_require_fish(self):
        s=assess(16,dict(wait_for_extra_fish=True))
        self.assertEqual((s["strict"],s["kills"],s["life"]),("TIMEOUT",57,1))

    def test_final_bad_cost(self):
        p=dict(inputs(),seed=16)
        p["events"][-1]["cost"]+=1
        r=Contact(p).run(330)
        self.assertEqual(r["outcome"],"INVALID")
        self.assertEqual(r["errors"][0]["t"],304.36)


if __name__=="__main__":
    unittest.main()
