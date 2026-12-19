import unittest
from types import SimpleNamespace
from viewer import f,simulate,traces

class Depth(unittest.TestCase):
    def setUp(self):
        b=self.b=object.__new__(f.Base)
        b.stage=SimpleNamespace(walls={(0,0)})
        b.motion_3d=True
        b.flights=[]
        b.pending=[]
        b.enemies={}
        b.log=[]
        b.trace_motion=True

    def test_surface(self):
        self.assertEqual(self.b.point3(dict(pos=(1,1))), (1,1,.4))
        self.assertEqual(self.b.point3(dict(pos=(0,0))), (0,0,.4))
        self.assertEqual(self.b.point3(dict(pos=(0,0),air=True)), (0,0,1.2))
        self.assertEqual(self.b.point3(dict(pos=(0,0),id=1)), (0,0,0))
        self.assertEqual(self.b.point3(dict(pos=(3,0),launch_z=.7),True), (3,0,.7))

    def test_range_independent(self):
        b=self.b
        e=dict(pos=(0,1),id=4)
        u=dict(pos=(0,0))
        self.assertEqual(b.hostile_distance(e,u),1)
        b.range_3d=True
        self.assertAlmostEqual(b.hostile_distance(e,u),1.16**.5)

    def test_flight(self):
        b=self.b
        target=dict(pos=(1,0),id=7,hidden=False)
        b.enemies[7]=target
        b.flights=[(1/30,(0,0,.4),10,(0,dict(name="x"),{},10,[target]))]
        for i in range(1,4):
            b.t=round(i/30,7)
            b.flight_step()
        self.assertFalse(b.pending)
        self.assertGreater(b.flights[0][1][2],0)
        b.t=4/30
        b.flight_step()
        self.assertEqual(len(b.pending),1)

    def test_live(self):
        paths=traces(simulate("g28/ranged/A05.json",20,"3d")["log"])
        self.assertIn(.4,{s["path"][0][1][2] for s in paths if s["path"]})
        self.assertTrue(all(len(p)==3 for s in paths for t,p in s["path"]))

if __name__=="__main__":unittest.main()

