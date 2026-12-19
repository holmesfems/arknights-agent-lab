"""Launch failure, interruption and post-release misses have different costs."""
import unittest
from types import SimpleNamespace
from viewer import f
from modes import configure

class FailedLaunch(unittest.TestCase):
    def setUp(self):
        class Trial(f.Base):pass
        configure(Trial,"direct-retry")
        b=self.b=object.__new__(Trial)
        b.log=[]
        b.pending=[]
        b.flights=[]
        b.writer_shots=[]
        b.trace_motion=True
        b.load={f.battle.INES:2}
        b.stage=SimpleNamespace(walls=set(),ridges={})
        b.dp=1
        b.cfg={"reset_on_skill":True}
        p=dict(dp_hit=1)
        u=self.u=dict(name=f.battle.INES,pos=(3,0),active=True,stun=0,p=p,next=1.,speed=7)
        e=self.e=dict(id=1,pos=(3,2),hidden=False)
        b.units={u["name"]:u}
        b.enemies={1:e}
        self.picks=[e]
        u["_aim"]=(p,self.picks,0)
        b.windups=[(.3,(.3,u,p,100,self.picks),10)]
        b.t=.2

    def test_dead(self):
        self.b.enemies.clear()
        self.b.land()
        self.assertEqual((self.u["next"],self.u["speed"],self.b.dp),(.2,0,1))
        self.assertEqual(self.b.log[-1]["event"],"launch_failed")
        self.assertFalse(self.b.flights)

    def test_disappears_on_launch_frame(self):
        self.b.t=.3
        self.e["hidden"]=True
        self.b.land()
        self.assertEqual(self.u["next"],.3)
        self.assertEqual(self.b.dp,1)

    def test_stunned_even_if_target_gone(self):
        self.u["stun"]=.5
        self.b.enemies.clear()
        self.b.land()
        self.assertEqual(self.u["next"],1.)
        self.assertEqual(self.b.log[-1]["event"],"interrupted")

    def test_interrupted(self):
        self.u["p"]={}
        self.b.land()
        self.assertEqual(self.u["next"],1.)
        self.assertFalse(self.b.flights)

    def test_one_of_two_survives(self):
        other=dict(id=2,pos=(3,3),hidden=False)
        self.picks.append(other)
        self.b.enemies={2:other}
        self.b.t=.3
        self.b.land()
        self.assertEqual(self.u["next"],1.)
        self.assertEqual(len(self.b.flights),1)
        self.assertEqual(self.b.dp,2)

    def test_post_launch(self):
        self.b.t=.3
        self.b.land()
        self.b.enemies.clear()
        self.b.t=.4
        self.b.land()
        self.assertEqual(self.u["next"],1.)
        self.assertEqual(self.b.dp,2)
        self.assertEqual(self.b.log[-1]["event"],"miss")

    def test_enemy_coin_lost(self):
        e=dict(id=6,next=3,stop=1.,coins=3,swing=[dict(name="old")])
        self.b.cancel_aim(e,"lost")
        self.assertEqual((e["next"],e["coins"]),(.2,3))

    def test_enemy_stun(self):
        e=dict(id=6,next=3,stop=1.,coins=3,swing=[dict(name="old")])
        self.b.cancel_aim(e,"disabled")
        self.assertEqual((e["next"],e["coins"]),(3,3))

if __name__=="__main__":unittest.main()

