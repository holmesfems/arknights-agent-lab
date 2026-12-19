import unittest
from modes import configure
from pulse_bars import detect,f

class PulseDisk(unittest.TestCase):
    def test_edges(self):
        cls=configure(type("Trial",(f.Base,),{}),"direct-mag-disk")
        b=cls(f.build(5),False)
        b.cfg.update(reach=.1,mag_center=True)
        def contains(p,area):
            return b.pulse_contains(dict(pos=p),dict(area=area),f.battle.cell(p))
        self.assertTrue(contains((.4,0),{(0,0)}))
        self.assertFalse(contains((.41,0),{(0,0)}))
        self.assertTrue(contains((.49,0),{(0,0),(1,0)}))
        area={(0,0),(1,0),(0,1)}
        self.assertFalse(contains((.45,.45),area))
        self.assertTrue(contains((.42,.42),area))
        configure(cls,"direct-mag-entry")
        self.assertTrue(contains((.41,0),{(0,0)}))
        self.assertFalse(cls.pulse_disk)

    def test_no_single_frame(self):
        samples=[(i/30,i,None,[(643,y,12)]) for i,y in enumerate([438,436,434,392,390,388])]
        self.assertEqual(detect(samples)["elapsed"],.1)
        with self.assertRaises(ValueError):detect(samples[:-1])

