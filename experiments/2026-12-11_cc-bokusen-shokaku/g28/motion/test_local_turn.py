import sys
sys.path.insert(0,"g28/motion")
import unittest
from math import dist
from escort_motion import f
from battle_stage import BaseStage,bend
from modes import configure


class LocalTurn(unittest.TestCase):
    def test_short_leg(self):
        for dx,dy in ((1,0),(0,1),(0,-1),(-1,0)):
            p=(0,0)
            o=(-dy,dx)
            s=[("MOVE",pt,None) for pt in (p,(dx,dy),(1.6*dx,1.6*dy))]
            delta=bend(s,o,.4,False,True)
            self.assertEqual(s[0][1],(-.4*dy,.4*dx))
            self.assertAlmostEqual(2.6+delta,sum(dist(a,b[1]) for a,b in
                                    zip([o]+[x[1] for x in s],s)))
            self.assertEqual(s[1][1],(dx,dy))

    def test_extension_guards_and_length(self):
        for walls,done,extended in [((),None,True),({(4,3)},None,False),
                                    ({(5,3)},None,False),((),2,False)]:
            s=[("MOVE",pt,None) for pt in ((7.4,5),(6,4),(6,3))]
            s.extend([("MOVE",(5,3),done),("MOVE",(4.4,3),None)])
            length=lambda:sum(dist(a[1],b[1]) for a,b in zip(s,s[1:]))
            start=length()
            delta=BaseStage._leave_diagonals(s,(8,5),[1],.4,walls,True,True)
            self.assertAlmostEqual(start+delta,length())
            self.assertEqual(s[1][1],(6.4,3.6))
            self.assertEqual(s[3][2],done)
            self.assertEqual(s[3][1]!=(5,3),extended)
            if extended:
                self.assertAlmostEqual(s[3][1][1],3.2)
                self.assertAlmostEqual(length(),dist(s[0][1],s[1][1])+dist(s[1][1],s[-1][1]))

    def test_reset(self):
        cls=type("Trial",(f.Base,),{})
        for mode in ("local-cage","inset","local","trimmed"):
            stage=configure(cls,"direct-"+mode)(f.build(5),False).stage
            self.assertEqual(stage.local_turn,mode.startswith("local"))
            self.assertEqual(stage.trimmed_leg,mode=="trimmed")

