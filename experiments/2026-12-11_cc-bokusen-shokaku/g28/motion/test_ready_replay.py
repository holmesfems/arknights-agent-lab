import unittest
from ready_replay import f,convert
from modes import configure


class ReadyTests(unittest.TestCase):
    def trial(self,start=4,budget=6,after=(),end=10):
        p=f.build(5)
        seq=p["events"]
        n=next(i for i,x in enumerate(seq) if x["op"]=="skill" and x["name"]==f.battle.INES)
        action=dict(seq[n],t=start,ready_timeout=budget)
        p["events"]=seq[:n]+[action]+list(after)
        class Trial(f.Base):
            def action(self,a):
                super().action(a)
                if a["op"]=="deploy" and a["name"]==f.battle.INES:
                    # Fixture with exactly five seconds of natural SP missing.
                    u=self.units[a["name"]]
                    u["sp"]=u["base"]["need"]-5
        r=configure(Trial,"direct-closure")(p,False).run(end,[],30)
        self.assertEqual(action["t"],start)
        return r

    def test_sp_wait(self):
        r=self.trial()
        self.assertFalse(r["errors"])
        skill=next(x for x in r["log"] if x["event"]=="skill_ready")
        self.assertAlmostEqual(skill["t"],8.1)
        self.assertAlmostEqual(skill["waited"],4.1)
        self.assertTrue(r["complete"])

    def test_already_ready(self):
        r=self.trial(9,0)
        self.assertFalse(r["errors"])
        self.assertEqual(next(x["waited"] for x in r["log"] if x["event"]=="skill_ready"),0)

    def test_timeout(self):
        r=self.trial(budget=.411)
        self.assertEqual(r["errors"][0]["reason"],"skill wait timeout")
        self.assertFalse(r["complete"])
        self.assertFalse(any(e["event"]=="skill" and e["name"]==f.battle.INES for e in r["log"]))

    def test_deadline(self):
        self.assertFalse(self.trial(budget=4.1)["errors"])

    def test_censor(self):
        r=self.trial(end=6)
        self.assertFalse(r["complete"])
        self.assertFalse(r["errors"])
        self.assertFalse(r["valid"])

    def test_conflict(self):
        for t in (4,4.01,5):
            r=self.trial(after=[dict(t=t,op="retreat",name=f.battle.INES)])
            self.assertIn("overlaps",r["errors"][0]["reason"])

    def test_invalid(self):
        self.assertIn("invalid",self.trial(budget=-1)["errors"][0]["reason"])

    def test_conversion(self):
        p=dict(events=[dict(op="skill",name="x",slot=1,t=4)])
        rows=[dict(game_t=3),dict(id="a",game_t=4,op="skill",condition=dict(skill_ready=True))]
        steps=[dict(id="a",op="skill",wait_ready_ms=3200)]
        a=convert(p,rows,steps)["events"][0]
        b=convert(p,rows,steps,"not_before")["events"][0]
        self.assertEqual(a["t"],3.11)
        self.assertEqual(b["t"],4)
        self.assertAlmostEqual(a["t"]+a["ready_timeout"],b["t"]+b["ready_timeout"])
        self.assertNotIn("ready_timeout",p["events"][0])
        self.assertEqual(convert(p,rows,[]),p)

