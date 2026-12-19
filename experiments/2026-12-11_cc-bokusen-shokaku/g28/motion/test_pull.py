import unittest
from viewer import f
from modes import configure

class PullTests(unittest.TestCase):
    def setUp(self):
        cls=configure(type("Trial",(f.Base,),{}),"direct-pull")
        self.b=object.__new__(cls)
        self.b.trace_motion=False

    def test_waypoint(self):
        e=dict(pos=(3,4),remaining=9,_path=[("MOVE",(4,0),2),("MOVE",(0,0),1)])
        self.b.pull_to(e,(0,2))
        self.assertEqual(e["remaining"],6)
        self.b.pull_to(e,(3,4))
        self.assertEqual(e["remaining"],9)
        self.assertEqual(len(e["_path"]),2)

    def test_wait_and_teleport(self):
        e=dict(pos=(3,4),remaining=5,_path=[("MOVE",(0,0),1),("WAIT_FOR_SECONDS",2,None)])
        self.b.pull_to(e,(3,0))
        self.assertEqual(e["remaining"],3)
        e["_path"].append(("APPEAR_AT_POS",(3,0),2))
        self.b.pull_to(e,(0,0))
        self.assertEqual(e["remaining"],3)
        self.assertEqual(e["pos"],(0,0))

    def test_legacy(self):
        self.b.project_pull=False
        e=dict(pos=(1,0),remaining=1)
        self.b.pull_to(e,(0,0))
        self.assertEqual(e,dict(pos=(0,0),remaining=1))

