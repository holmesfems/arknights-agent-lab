"""Geometric invariants and APK root collision tests."""
import unittest
from math import dist
from viewer import f
from modes import configure
from battle_stage import bend,BaseStage

class Turns(unittest.TestCase):
    def test_tangent(self):
        for i,j in ((1,0),(0,-1),(-1,0),(0,1)):
            for sign in (-1,1):
                origin=(-i,-j)
                path=[("MOVE",(-j*d*sign,i*d*sign),0 if d==3 else None) for d in range(4)]
                diff=bend(path,origin,.4)
                points=[origin]+[a[1] for a in path]
                self.assertAlmostEqual(sum(dist(p,q) for p,q in zip(points,points[1:])),4+diff)
                # Interpolate at the near obstacle edge, .4 along the new direction.
                entry=points[1]
                edge=tuple(a*.6+b*.4 for a,b in zip(entry,points[2]))
                self.assertAlmostEqual(abs(edge[0]),.4)
                self.assertAlmostEqual(abs(edge[1]),.4)
                self.assertEqual(path[-1],("MOVE",(-j*3*sign,i*3*sign),0))

    def test_unchanged(self):
        for first in [('MOVE',(0,0),0),('WAIT_FOR_SECONDS',1,0)]:
            steps=[first,('MOVE',(1,0),None),('MOVE',(2,0),1)]
            self.assertEqual(bend(steps,(0,-1),.4),0)
            self.assertEqual(steps[0],first)

    def test_reversal(self):
        for done in (None,0):
            e=dict(pos=(.3,0),_path=[('MOVE',(1,0),1),('MOVE',(0,0),done)],remaining=1.3)
            BaseStage._resume_edge(e)
            self.assertAlmostEqual(e["remaining"],.7 if done is None else 1.3)

class Contact(unittest.TestCase):
    def test_radius(self):
        trial=configure(type("Trial",(f.Base,),{}),"direct-contact")
        b=trial(f.build(5),False)
        e=dict(pos=(0,0))
        self.assertEqual(len([k for k in trial.actor_radii if k.startswith("char_")]),13)
        for name in [*f.battle.OPS,f.battle.CLONE,f.battle.CENTER]:
            u=dict(pos=(2.25,0),name=name)
            self.assertTrue(b.hostile_in_range(e,u,2))
            self.assertEqual(b.hostile_distance(e,u),2.25)
            self.assertFalse(b.hostile_in_range(e,u,1.999))
            self.assertFalse(b.hostile_in_range(e,dict(u,pos=(.01,0)),0))
        self.assertFalse(b.hostile_in_range(e,dict(name="unknown",pos=(2.1,0)),2))
        configure(trial,"direct-tangent")
        self.assertFalse(b.hostile_in_range(e,u,2))

if __name__=="__main__":unittest.main()
