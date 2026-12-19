import unittest
from viewer import f
from modes import configure
from battle_stage import WRITER
from detectors import detectors

class Stub:
    def __init__(self,*args):
        self.glyphs={(0,0):"Empty"}
        self.walls=set()
        self.log=[]
        self.walk=0.
    def _log(self,t,op,**kw):
        self.log.append((round(t,5),op))
    def _advance(self,e,t,now,factor):
        self.walk+=(t-now)*factor
        return False

class Ink(unittest.TestCase):
    def setUp(self):
        class Trial(f.Base):pass
        self.stage=s=detectors(Stub)()
        s.write_windup=configure(Trial,"direct-ink").write_windup
        self.e=dict(name=WRITER,id=1,pos=(0,0),stolen=False,stealing=False,
                    hidden=False,stun=0,_scan=1.)
        self.assertAlmostEqual(s.write_windup,.6)
        s.move(self.e,1.,1.,1.)
        self.assertEqual(s.glyphs[0,0],"Empty")
        self.assertEqual(s.log,[(1.,"write_start")])

    def test_boundary(self):
        s=self.stage
        s.move(self.e,1.59,.59,1.)
        self.assertEqual(s.glyphs[0,0],"Empty")
        s.move(self.e,1.6,.01,1.)
        self.assertEqual(s.glyphs[0,0],"Camp")
        self.assertEqual(s.log[-1],(1.6,"write"))
        self.assertAlmostEqual(s.walk,1.)

    def test_step_across(self):
        self.stage.move(self.e,2.,1.,1.)
        self.assertEqual(self.stage.log[-1],(1.6,"write"))
        self.assertAlmostEqual(self.stage.walk,1.4)

    def test_contested(self):
        self.stage.glyphs[0,0]="Occupied"
        self.stage.move(self.e,1.7,.7,1.)
        self.assertEqual(self.stage.glyphs[0,0],"Occupied")
        self.assertEqual(self.stage.log[-1],(1.6,"write_cancel"))

    def test_disabled(self):
        self.e["stun"]=2
        self.stage.move(self.e,1.1,.1,1.)
        self.assertNotIn("_writing",self.e)
        self.assertEqual(self.stage.log[-1][1],"write_cancel")

    def test_control(self):
        b=configure(type("Trial",(f.Base,),{}),"direct-rejoin")
        self.assertEqual(b.write_windup,0)

