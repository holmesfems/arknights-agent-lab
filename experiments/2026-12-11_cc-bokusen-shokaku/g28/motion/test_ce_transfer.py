"""Shared combat rules and optional CE-6 search cadence."""
import unittest
from viewer import f
from modes import configure

class Transfer(unittest.TestCase):
    def setUp(self):
        class Trial(f.Base):
            motion_3d=False
            def hit(self, name, e, power, kind):
                self.result=power
        configure(Trial,"direct-contact3")
        b=self.b=object.__new__(Trial)
        b.motion_3d=False
        b.trace_motion=False
        b.log=[]; b.load={}; b.pending=[]; b.writer_shots=[]; b.flights=[]
        b.t=.3
        p=dict(type="physical")
        u=self.u=dict(name="actor",pos=(0,0),stun=0,active=False,p=p,atk=102.25,order=1)
        e=self.e=dict(id=1,pos=(.1,0),hidden=False,atk=200,weaken=40,stolen=False)
        b.units={"actor":u}
        b.enemies={1:e}
        b.windups=[(.3,(.3,u,p,99,[e]),8)]
        b.cfg=dict(coin_scale=.5,attack_block_radius=.65)
    def resolve(self,replace=False):
        b=self.b
        b.land()
        self.assertEqual(b.flights[0][-1][3],102.25)
        self.u["atk"]=123.75
        if replace:b.units["actor"]=dict(self.u,atk=999)
        b.t=.3333333
        b.land()
        return b.result
    def test_current(self):
        self.assertEqual(self.resolve(),123.75)
    def test_redeploy(self):
        self.assertEqual(self.resolve(True),102.25)
    def test_snapshot(self):
        self.u["p"]["attack_phase"]="release"
        self.assertEqual(self.resolve(),102.25)
        self.assertEqual(self.b.impact_attack(self.u,dict(_jump=True),7),7)
    def test_enemy(self):
        b=self.b
        self.assertEqual(b.hostile_power(1,200),160)
        self.assertEqual(b.hostile_power(1,100,True),80)
        b.enemies.clear()
        self.assertEqual(b.hostile_power(1,100,True),100)
    def test_guide(self):
        b=self.b
        b.land()
        b.t=.3333333
        self.e.update(_guide_time=b.t,_guide_point=(.1,0),pos=(1.,0))
        b.land()
        self.assertEqual(b.result,102.25)
    def test_contact(self):
        b=self.b
        self.e.update(pos=(.7,0),_before_move=(.74,0))
        b.t=1/30
        self.assertTrue(b.contact_check(self.e,self.u,False))
        b.t=2/30
        self.assertFalse(b.contact_check(self.e,self.u,False))
        self.e.update(pos=(.45,0))
        self.assertTrue(b.contact_check(self.e,self.u,False))
    def test_switches(self):
        cls=type(self.b)
        self.assertFalse(cls.search_ticks)
        configure(cls,"direct-ce6")
        self.assertTrue(cls.search_ticks and cls.contact_ticks)
        configure(cls,"direct-local-bounce-transition")
        self.assertFalse(cls.impact_stats or cls.guide_before_move or cls.contact_ticks or cls.search_ticks)

