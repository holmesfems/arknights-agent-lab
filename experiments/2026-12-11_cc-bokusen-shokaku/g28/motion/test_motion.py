import unittest
from viewer import f,simulate,traces

class Motion(unittest.TestCase):
    def setUp(self):
        self.b=b=object.__new__(f.Base)
        b.pending=[]
        b.windups=[]
        b.writer_shots=[]
        b.flights=[]
        b.log=[]
        b.units={}
        b.trace_motion=True
        b.load={}
        self.u=u=dict(name="ウァン",pos=(0,0),stun=0,active=False,p={})
        self.e=e=dict(id=1,pos=(1,0),hidden=False)
        b.enemies={1:e}
        b.units[u["name"]]=u
        b.windups=[(.3,(.3,u,u["p"],100,[e]),8)]
        b.t=.3

    def test_stun(self):
        self.u["stun"]=1
        self.b.land()
        self.assertFalse(self.b.flights)
        self.assertEqual(self.b.log[0]["event"],"interrupted")

    def test_lost_before_release(self):
        self.b.enemies.clear()
        self.b.land()
        self.assertFalse(self.b.flights)

    def test_lost_in_air(self):
        b=self.b
        b.land()
        b.enemies.clear()
        b.t=.34
        b.land()
        self.assertFalse(b.flights)
        self.assertEqual(b.log[-1]["event"],"miss")

    def test_retreat_after_launch(self):
        b=self.b
        b.land()
        b.units.clear()
        for i in range(10,14):
            b.t=round(i/30,7)
            b.flight_step()
        self.assertEqual(len(b.pending),1)
        self.assertAlmostEqual(b.pending[0][0],13/30)

    def test_tracking(self):
        b=self.b
        b.land()
        self.e["pos"]=(0,2)
        b.t=.3333333
        b.flight_step()
        self.assertEqual(b.flights[0][1],(0,8/30))

    def test_mantra(self):
        b=self.b
        u=dict(name="マントラ",active=True)
        for slot,speed in [(2,10),(3,18)]:
            b.load[u["name"]]=slot
            self.assertEqual(b.motion_speed(u),speed)
        u["active"]=False
        self.assertEqual(b.motion_speed(u),15)

    def test_trace(self):
        r=simulate("g28/ranged/A05.json",24,True)
        paths=traces(r["log"])
        self.assertTrue(paths)
        for shot in paths:
            self.assertAlmostEqual(shot["launch"]*30,round(shot["launch"]*30),places=5)
            if shot["path"]:
                self.assertAlmostEqual(shot["path"][0][0],shot["launch"],places=5)
        self.assertFalse(simulate("g28/ranged/A05.json",24,False)["errors"])

if __name__=="__main__":unittest.main()

