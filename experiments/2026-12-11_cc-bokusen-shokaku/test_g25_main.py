import json
import subprocess
import sys
import unittest

from battle import Battle, simulate, CAGE
from g25_eval import read, ROOT, pairs

TOP = read(ROOT/"review_goal2_out/audit_batch_top_plans.json")[0]


class Outcomes(unittest.TestCase):
    def test_old_right_censor(self):
        code = """from battle import simulate
import json
with open('../review_goal2_out/audit_batch_top_plans.json', encoding='utf8') as f:
    p=json.load(f)[0]
print(json.dumps([simulate(p,t)['metrics']['defense'] for t in (175,200)]))"""
        out = subprocess.check_output([sys.executable,"-B","-X","utf8","-c",code],cwd=ROOT/"g25_old")
        self.assertEqual(json.loads(out),[175,176.7])

    def test_timeout_then_defeat(self):
        a,b = (simulate(TOP,t) for t in (175,200))
        self.assertEqual((a["outcome"],b["outcome"]),("TIMEOUT","DEFEAT"))
        self.assertTrue(a["metrics"]["censored"])
        self.assertFalse(b["metrics"]["censored"])
        self.assertGreater(b["metrics"]["defense"],175)

    def test_diagnostic_and_unknown_not_valid(self):
        a=simulate(TOP,2)
        self.assertEqual(a["outcome"],"UNKNOWN")
        self.assertIsNone(a["metrics"])
        b=simulate({"events":[dict(t=0,op="invalid")]},1,True)
        self.assertFalse(b["valid"])
        self.assertTrue(b["errors"])
        self.assertEqual(b["outcome"],"UNKNOWN")
        self.assertEqual(simulate({"events":[dict(t=0,op="invalid")]},1)["outcome"],"INVALID")

    def test_leak_before_action(self):
        end=simulate({"events":[]},200)["metrics"]["defense"]
        r=simulate({"events":[dict(t=end,op="invalid")]},200)
        self.assertEqual(r["outcome"],"DEFEAT")
        self.assertFalse(r["complete"])
        self.assertFalse(r["valid"])
        self.assertIsNone(r["metrics"])

    def test_cage_hit_budget(self):
        b=Battle({"events":[]},False)
        c=b.create(CAGE,(4,3),"up",dict(hp=b.cfg["cage_hp"],defense=0,atk=0,block=99,type="none"),token=True)
        c["caught"]={1}
        b.wound(2,c,10000,"physical")
        for remaining in [2,1,0]:
            b.wound(1,c,10000,"physical")
            self.assertEqual(c["hp"],remaining)
            self.assertEqual(CAGE in b.units,remaining>0)

    def test_pairs_empty_tie_and_order(self):
        r=pairs({"a":[],"b":[(90,[1],[3])],"c":[(90,[2],[3])],"d":[(90,[2],[4])]})
        self.assertEqual((r["n"],r["mean"]),(2,.5))
