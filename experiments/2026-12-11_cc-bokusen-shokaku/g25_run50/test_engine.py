import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine import Run50,HERE,DATA,MANTRA,TRAG,HOS,ASC,INES,SAI


class Replay(unittest.TestCase):
    def setUp(self):
        self.plan=json.loads((HERE/"plan.json").read_text(encoding="utf8"))

    def test_start(self):
        b=Run50(self.plan)
        r=b.run(10,[0,4.3,8.36,8.64])
        self.assertFalse(r["errors"])
        self.assertEqual([x["slots"] for x in r["frames"][:2]],[3,4])
        self.assertEqual(b.units[MANTRA]["cost"],11)
        self.assertAlmostEqual(b.units[MANTRA]["atk"],555.72)
        self.assertEqual(b.used[INES],1)
        self.assertEqual(b.spec[ASC][1]["duration"],35)

    def test_bad_price_rejected(self):
        self.plan["events"][0]["cost"]=0
        r=Run50(self.plan).run(330)
        self.assertEqual(r["outcome"],"INVALID")
        self.assertIn("cost mismatch",r["errors"][0]["reason"])

    def test_summon_finish(self):
        b=Run50(self.plan)
        b.kills=len(DATA["spawns"])
        b.stage.camps.append((301,(2,2)))
        b.enemies[b.kills]=dict(name="操戈")
        self.assertTrue(b.goal())
        b.enemies[b.kills+1]=dict(name="浪裏玄跳")
        self.assertTrue(b.goal())
        b.wait_for_extra_fish=True
        self.assertFalse(b.goal())
        b.enemies.clear()
        b.kills-=1
        self.assertFalse(b.goal())
        b.kills+=1
        b.life=0
        self.assertFalse(b.goal())

    def test_post_loss_never_scores(self):
        b=Run50(self.plan,True)
        r=b.run(330)
        self.assertEqual(r["outcome"],"UNKNOWN")
        self.assertFalse(r["valid"])
        self.assertEqual([e["name"] for e in r["log"] if e["event"]=="transport"],[TRAG,MANTRA])
        self.assertEqual([e["pos"] for e in r["log"] if e["event"]=="deploy" and e["name"]==HOS],
                         [(7,0),(6,1)])
        self.assertEqual(sum(e["event"]=="last_stand" for e in r["log"]),2)

    def test_sampling_invariance(self):
        r=Run50(self.plan).run(120)
        s=Run50(self.plan).run(120,[.001,12.315,110.345])
        self.assertEqual(r["log"],s["log"])


if __name__=="__main__":
    unittest.main()
