import sys,unittest
sys.path.insert(0,"g28/motion")
from soldier_window import disappear, f,configure
from soldier_start import KEY,build

class SoldierStart(unittest.TestCase):
    def test_window(self):
        rows=[(i/30,i,range(n)) for i,n in enumerate([2,2,2,1,1,1,0,0,0])]
        self.assertEqual(disappear(rows,2),(3/30,3))
        self.assertEqual(disappear(rows,1),(6/30,6))
        self.assertIsNone(disappear(rows[:3]+rows[4:],2))

    def test_mismatch(self):
        def doc(dt):
            return dict(actors={KEY:dict(spine=[dict(animations=[dict(name="Start",duration=dt,
                events=[("OnStart",5/30)])])])})
        with self.assertRaises(ValueError):build(doc(1),doc(2))

    def test_controls(self):
        cls=type("Trial",(f.Base,),{"trace_motion":True})
        for name,delay,radius in (("soldier-area",1,.9),("soldier-tile",1,.9),
               ("soldier-contact",1,.9),("soldier-start",1,.8),("soldier-event",5/30,.8),("write-line",0,.8)):
            b=configure(cls,"direct-"+name)(f.build(5),False)
            b.spawn(501,KEY,0)
            e=b.enemies[501]
            self.assertAlmostEqual(b.stage.absorb_radius,radius)
            self.assertAlmostEqual(e["_wait"],delay)
            self.assertEqual(e["hidden"],False)
            if delay:
                pos=e["pos"]
                b.stage.move(e,delay,delay,1.)
                self.assertEqual(e["pos"],pos)
                self.assertAlmostEqual(e["_wait"],0)
            self.assertEqual(bool(b.write_recovery),name not in ("soldier-area","soldier-tile"))

