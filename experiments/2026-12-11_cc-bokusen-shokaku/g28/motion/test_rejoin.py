from math import dist
import unittest
from viewer import f
from modes import configure
from battle_stage import BaseStage

class Rejoin(unittest.TestCase):
    def route(self,pos,q,done=None,enabled=True,air=False):
        e=dict(pos=pos,air=air,_path=[("MOVE",q,1),("MOVE",(0,0),done)],
               remaining=dist(pos,(0,0))+dist(q,(0,0)))
        BaseStage._resume_edge(e,enabled)
        return e

    def test_adjacent(self):
        for x,y in ((1,0),(0,1),(-1,0),(0,-1)):
            for sign in (-1,1):
                a=(x*.32+y*sign*.1,y*.32+x*sign*.1)
                e=self.route(a,(x,y))
                self.assertEqual(e["_path"],[("MOVE",(x,y),1)])
                self.assertAlmostEqual(e["remaining"],dist(a,(x,y)))

    def test_constraints(self):
        a=(.2,.1)
        for target in ((1,1),(-1,0),(0,-1),(2,0)):
            self.assertEqual(len(self.route(a,target)["_path"]),2)
        for opts in (dict(done=0),dict(enabled=False),dict(air=True)):
            self.assertEqual(len(self.route(a,(1,0),**opts)["_path"]),2)

    def test_configuration(self):
        class Trial(f.Base):pass
        for mode,turn,edge in (("direct-rejoin-edge",True,True),("direct-rejoin",True,False),
                               ("direct-edge",False,True),("direct-contact",False,False)):
            b=configure(Trial,mode)(f.build(5),False)
            self.assertEqual((b.stage.rejoin_motion,b.stable_stone_edge),(turn,edge))

