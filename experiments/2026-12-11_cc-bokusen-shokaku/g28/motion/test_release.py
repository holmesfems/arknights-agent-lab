import unittest
from types import SimpleNamespace
from viewer import f,simulate
from modes import configure

class Release(unittest.TestCase):
    def setUp(self):
        class Trial(f.Base):pass
        configure(Trial,"release")
        self.b=b=object.__new__(Trial)
        b.pending=[]
        b.windups=[]
        b.writer_shots=[]
        b.flights=[]
        b.log=[]
        b.dp=1
        b.stage=SimpleNamespace(walls=set())
        b.trace_motion=True
        b.load={"イネス":2}
        self.u=u=dict(name="イネス",pos=(3,0),stun=0,active=True,p={"dp_hit":1})
        self.e=e=dict(id=1,pos=(3,2),hidden=False)
        b.enemies={1:e}
        b.units={u["name"]:u}
        b.windups=[(.3,(.3,u,u["p"],100,[e]),10)]
        b.t=.3

    def test_once(self):
        b=self.b
        b.t=.2
        b.land()
        self.assertEqual(b.dp,1)
        b.t=.3
        b.land()
        b.land()
        self.assertEqual(b.dp,2)
        self.assertEqual(len(b.flights),1)
        self.assertEqual([e["event"] for e in b.log],["attack_dp","launch"])

    def test_before_cancel(self):
        self.b.enemies.clear()
        self.b.land()
        self.assertEqual(self.b.dp,1)
        self.assertEqual(self.b.log[0]["event"],"interrupted")

    def test_after_cancel(self):
        self.b.land()
        self.b.enemies.clear()
        self.b.t=.4
        self.b.land()
        self.assertEqual(self.b.dp,2)
        self.assertEqual(self.b.log[-1]["event"],"miss")

    def test_source_gone(self):
        self.b.units.clear()
        self.b.land()
        self.assertEqual(self.b.dp,1)

    def test_real_cycle(self):
        log=simulate("g28/ranged/A05.json",20,"release")["log"]
        def times(kind):return [e["t"] for e in log if e["event"]==kind and e.get("name")=="イネス"]
        self.assertTrue(times("launch"))
        self.assertEqual(times("launch"),times("attack_dp"))
        for t,x in zip(times("attack"),times("launch")):
            self.assertTrue(8.9999 <= 30*(x-t) < 10.0001)

if __name__=="__main__":unittest.main()

