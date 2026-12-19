import sys
sys.path.insert(0,"g28/motion")
from escort_hits import detect,project,f
from battle_stage import BaseStage,bend
from modes import configure
import unittest
from math import dist


class EscortMotion(unittest.TestCase):
    def test_inset_length_and_waypoint(self):
        for walls,done,expected in [((),None,True),({(7,3)},None,False),((),1,False)]:
            steps=[("MOVE",(7.4,5),None),("MOVE",(6,4),None),("MOVE",(6,3),done),("MOVE",(5,3),2)]
            length=lambda:sum(dist(a[1],b[1]) for a,b in zip(steps,steps[1:]))
            before=length()
            d=BaseStage._leave_diagonals(steps,(8,5),[1],.4,walls,True)
            self.assertAlmostEqual(before+d,length())
            self.assertEqual(steps[-1],("MOVE",(5,3),2))
            self.assertEqual(steps[1][1]==(6.4,3.6),expected)
            if done is not None:
                self.assertEqual(steps[2],("MOVE",(6,3),done))

    def test_cropped_tangent(self):
        for length,eligible in ((1.5,False),(1.6,True),(2,True)):
            steps=[("MOVE",(0,0),None),("MOVE",(1,0),None),("MOVE",(length,0),1)]
            d=bend(steps,(0,-1),.4,True)
            self.assertEqual(d<0,eligible)
            self.assertEqual(steps[-1],("MOVE",(length,0),1))
            if eligible:
                self.assertAlmostEqual(.6*steps[0][1][1]+.4*steps[1][1][1],-.4)
                self.assertAlmostEqual(sum(dist(a,b) for a,b in zip([(0,-1)]+[s[1] for s in steps],
                                       [s[1] for s in steps])),1+length+d)

    def test_configuration_isolation(self):
        cls=type("Trial",(f.Base,),{})
        for mode,turn,trim,block in [("trimmed-cage",True,True,True),("inset",True,False,False),
                                     ("soldier-cage",False,False,True),("body-stamp",False,False,False)]:
            p=f.build(5)
            b=configure(cls,"direct-"+mode)(p,False)
            self.assertEqual((b.stage.inset_turn,b.stage.trimmed_leg,b.cfg["block_soldier"]),(turn,trim,block))
        p=dict(p,model=dict(p.get("model",{}),block_soldier=False))
        self.assertFalse(configure(cls,"direct-inset-cage")(p,False).cfg["block_soldier"])

    def test_detection_needs_contiguous_frames(self):
        a=(4.,1,None,(3200,800))
        b=(4.03,2,None,(2500,802))
        self.assertEqual(detect([a,b],4.),[4.,1,801])
        self.assertIsNone(detect([a,(4.04,3,*b[2:])],4.))
        self.assertIsNone(detect([a,b],5.6))
        self.assertLess(project((5,3)),project((6,3)))

