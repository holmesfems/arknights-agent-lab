"""Cage geometry on synthetic units, with no movie times or spawn ids."""
import unittest
from viewer import f
from modes import configure

class Capture(unittest.TestCase):
    def trial(self,mode,**settings):
        plan=f.build(5)
        plan["model"]=dict(plan.get("model",{}),**settings)
        b=configure(type('Trial',(f.Base,),{}),mode)(plan,False)
        b.enemies={i:dict(id=i,name='dummy',pos=(3+x,1+y),hidden=False,life=1,
                         block=None,need=1) for i,(x,y) in enumerate(
                         [(0,0),(.65,0),(0,-.65),(.51,.51),(-.71,0)])}
        b.cage((3,1),dict(end=5),b.enemies[0])
        return b.units[b.cage_name((3,1))]["caught"]

    def test_circle(self):
        self.assertEqual(self.trial("direct-capture"),{0,1,2})

    def test_original_tile(self):
        self.assertEqual(self.trial("direct-entry"),{0})

    def test_override(self):
        self.assertEqual(self.trial("direct-capture",cage_radius=0),{0})

class NormalAttack(unittest.TestCase):
    def test_speed_only_when_inactive(self):
        cls=configure(type('Trial',(f.Base,),{}),'direct-orb')
        b=cls(f.build(5),False)
        actor=dict(name=f.battle.TRAG,active=False)
        self.assertEqual(b.motion_speed(actor),10)
        actor["active"]=True
        self.assertEqual(b.motion_speed(actor),0)

    def test_motion_sequence(self):
        cls=configure(type("Trial",(f.Base,),{"trace_motion":True}),"direct-orb")
        b=cls(f.build(5),False)
        r=b.run(24,[],30)
        self.assertFalse(r["errors"])
        log=[e for e in r["log"] if e.get("name")==f.battle.TRAG and e["t"]>22]
        times={x["event"]:x["t"] for x in log}
        self.assertAlmostEqual(times["launch"]-times["attack"],.2,places=6)
        self.assertLess(times["launch"],times["flight"])
        self.assertLess(times["flight"],times["impact"])
        self.assertTrue(all(len(x["pos"])==3 for x in log if x["event"]=="flight"))

    def test_normal_in_flight_does_not_apply_skill_mark(self):
        cls=configure(type("Trial",(f.Base,),{}),"direct-orb")
        b=cls(f.build(5),False)
        r=b.run(24,[],30)
        u=b.units[f.battle.TRAG]
        base,s3=b.spec[f.battle.TRAG]
        target=b.visible()[0]
        target.update(nerve=0,mark=0,burst=0)
        u.update(active=True,p=s3)
        b.pending=[(b.t,u,base,100,[target])]
        b.land()
        self.assertGreater(target["nerve"],0)
        self.assertEqual(target["mark"],0)

if __name__=="__main__":unittest.main()
