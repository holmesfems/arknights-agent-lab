import sys,unittest
sys.path.insert(0,"g28/motion")
from opening_order import measure,zones,f
from modes import configure

class OpeningOrderTest(unittest.TestCase):
    def test_isolate(self):
        def setup(mode):return configure(type("Trial",(f.Base,),{}),"direct-"+mode)
        base=setup("tile")
        for mode in ("imprint-radius","imprint-nerve","tile-nerve"):
            c=setup(mode)
            self.assertEqual(c.wave_clock,base.wave_clock)
            self.assertEqual(c.diagonal_exit,base.diagonal_exit)
            self.assertEqual(c.stamp_lead,10/30 if "imprint" in mode else 0)
            self.assertTrue(c.profile_nerve_radius)
            self.assertEqual(c.first_nerve_frames,2 if "nerve" in mode else None)
            self.assertEqual(c.roster_trag,"nerve" in mode)
            configure(c,"direct-tile")
            self.assertFalse(c.profile_nerve_radius)
            self.assertFalse(c.roster_trag)
            self.assertIsNone(c.first_nerve_frames)

    def test_failed_swing(self):
        log=[dict(t=17,event="attack",name="イネス",launch=17.3),
             dict(t=17.3,event="launch_failed",name="イネス")]
        log.extend(dict(event="kill",t=t,id=i) for i,t in enumerate((17.2,31,38)))
        row=measure(log,dict(swings=[dict(t=17.4)]))
        self.assertEqual(row["delta"],[-3])
        self.assertEqual(row["releases"],[])
        self.assertEqual(row["impacts"],[])
        self.assertEqual(len(row["fails"]),1)

    def test_missing_zone(self):
        log=[dict(event="attack",name=f.battle.TRAG,targets=[q],t=t) for q,t in enumerate((39,41,43))]
        log.extend([dict(event="impact",name=f.battle.TRAG,target=q,t=t,pos=[3,y,0])
                    for q,t,y in [(1,41.2,1.2),(2,43.2,0)]])
        self.assertEqual(zones(log),[None,"near","upper"])

