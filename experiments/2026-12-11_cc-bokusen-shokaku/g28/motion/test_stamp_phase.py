import unittest
from stamp_phase import onset
from viewer import f
from modes import configure

class StampPhase(unittest.TestCase):
    def test_signals(self):
        self.assertEqual(onset([False,True,False,True,True,True]),3)
        with self.assertRaises(StopIteration):
            onset([False,True,True])

    def test_phases(self):
        cls=type("Trial",(f.Base,),{})
        p=f.build(5)
        for mode,shift in [("imprint",10/30),("imprint-tile",10/30),("periodic",0),("tile",0)]:
            b=configure(cls,"direct-"+mode)(p,False)
            s=b.stage
            self.assertAlmostEqual(s.next_stamp,20-shift)
            s.tick(s.next_stamp,[],[])
            self.assertAlmostEqual(s.pending_print,20.3)
            self.assertAlmostEqual(s.next_stamp,60-shift)
            self.assertEqual(b.cfg["gate_delay"],0 if mode in ("periodic","imprint") else .2)

    def test_stage_priority(self):
        p=f.build(5)
        p["stage"]=dict(p.get("stage",{}),stamp_first=15,print_delay=.12)
        cls=configure(type("Trial",(f.Base,),{}),"direct-imprint")
        b=cls(p,False)
        self.assertEqual(b.stage.next_stamp,15)
        self.assertEqual(b.stage.cfg["print_delay"],.12)

