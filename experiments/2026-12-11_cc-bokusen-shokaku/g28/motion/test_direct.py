import unittest
from viewer import simulate, f
from modes import configure

class Direct(unittest.TestCase):
    def setUp(self):
        class Trial(f.Base):pass
        configure(Trial,"direct-retry")
        self.b=b=object.__new__(Trial)
        self.u=u=dict(name="水影")
        b.t=.2
        b.log=[]
        b.units={}
        b.trace_motion=True
        b.pending=[]
        b.flights=[]
        b.windups=[]
        b.writer_shots=[]
        self.e=dict(id=1,radius=2,coins=0,next=4.5,stop=.3,swing=[u])

    def test_no_target(self):
        self.b.cancel_aim(self.e,"lost")
        self.assertEqual(self.e["next"],.2)
        self.assertEqual(self.e["stop"],.2)
        self.assertTrue(self.b.log[-1]["retry"])

    def test_not_range_exit(self):
        self.b.units["水影"]=self.u
        self.b.cancel_aim(self.e,"lost")
        self.assertEqual(self.e["next"],4.5)

    def test_no_retry_on_stun(self):
        self.b.cancel_aim(self.e,"disabled")
        self.assertEqual(self.e["next"],4.5)

    def test_retry_at_deadline(self):
        self.b.t=.3
        self.b.cancel_aim(self.e,"lost")
        self.assertEqual(self.e["next"],.3)

    def test_detach(self):
        b=self.b
        u=dict(name=f.battle.TRAG,active=False,stun=0,p={})
        b.units[u["name"]]=u
        b.windups=[(.2,(.2,u,{},100,[{}]),0)]
        b.land()
        self.assertEqual(b.log[-1]["event"],"interrupted")

    def test_real_attack(self):
        plan="g28/ranged/A05.json"
        log=simulate(plan,45,"direct-retry")["log"]
        begins=[e for e in log if e.get("direct")]
        self.assertTrue(begins)
        self.assertTrue(any(e.get("name")==f.battle.TRAG and e["event"]=="attack" and not e.get("direct") for e in log))
        self.assertTrue(all(e["name"]==f.battle.TRAG and 5.9999<=(e["impact"]-e["t"])*30<7 for e in begins))
        releases=[e for e in log if e.get("name")==f.battle.TRAG and e["event"]=="launch"]
        self.assertTrue(releases)
        for release in releases:
            self.assertTrue(any(e.get("source")==f.battle.TRAG and e.get("target")==release["target"]
                                and e["t"]==release["t"] and e["event"]=="hit" for e in log))
        self.assertFalse(any(e.get("name")==f.battle.TRAG and e["event"]=="flight" for e in log))

if __name__=="__main__":unittest.main()

