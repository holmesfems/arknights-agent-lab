import unittest
from math import dist
from viewer import f
from battle_stage import BaseStage
from modes import configure

class Entry(unittest.TestCase):
    def setUp(self):
        self.stage=object.__new__(BaseStage)
        self.stage.diagonal_entry=.4

    def test_cardinal_to_diagonal(self):
        for dx,dy in [(1,0),(-1,0),(0,-1),(0,1)]:
            target=(dx+dy,dy-dx)
            path=[("MOVE",(0,0),None),("MOVE",target,0)]
            diff=self.stage._early_diagonals(path,(-dx,-dy))
            self.assertEqual(path[0][1],(-.4*dx,-.4*dy))
            self.assertAlmostEqual(diff,dist(path[0][1],target)-2**.5-.4)
            self.assertEqual(path[-1],("MOVE",target,0))

    def test_keep_checkpoints_and_reverse(self):
        for origin,end,done in [((-1,0),(1,1),0),((-.3,0),(1,1),None),
                                ((-1,0),(-1,1),None),((-1,0),(0,1),None)]:
            path=[("MOVE",(0,0),done),("MOVE",end,1)]
            self.assertEqual(self.stage._early_diagonals(path,origin),0)
            self.assertEqual(path[0][1],(0,0))

    def test_wait(self):
        path=[("WAIT",1,0),("MOVE",(0,0),None),("MOVE",(1,1),1)]
        self.assertEqual(self.stage._early_diagonals(path,(-1,0)),0)

    def test_circle(self):
        trial=configure(type("Trial",(f.Base,),{}),"direct-circle")
        b=object.__new__(trial)
        b.cfg={"reach":.1}
        e=dict(pos=(.44,.44))
        self.assertTrue(b.overlaps(e,{(1,1)}))
        e["pos"]=(.42,.42)
        self.assertFalse(b.overlaps(e,{(1,1)}))
        self.assertTrue(b.overlaps(e,{(0,1)}))

    def test_mode_and_overrides(self):
        trial=configure(type("Trial",(f.Base,),{}),"direct-entry")
        plan=f.build(5)
        plan["model"]=dict(plan.get("model",{}),reach=.17,gate_delay=.37)
        b=trial(plan,False)
        self.assertEqual((b.cfg["reach"],b.cfg["gate_delay"],b.stage.diagonal_entry),(.17,.37,.4))
        configure(trial,"direct-retry")
        self.assertFalse(trial.entry_motion)
        self.assertEqual(trial(plan,False).stage.diagonal_entry,0)

if __name__=="__main__":unittest.main()
