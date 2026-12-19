import unittest
from viewer import f
from modes import configure
from hostile_fit import fit
from baked_events import Baked

class HostileCeiling(unittest.TestCase):
    def test_slow_plateau(self):
        delay=f.Base.animation_delay
        for base in (.25,.4,.6):
            for speed in (20,30,72,80,100):
                self.assertEqual(delay(base,speed,100),base)
            self.assertAlmostEqual(delay(base,200,100),base/2)
        self.assertEqual(delay(.5,80,80),.5)
        self.assertAlmostEqual(delay(.5,100,80),.4)

    def test_scope(self):
        class Trial(f.Base):pass
        configure(Trial,"direct-ceiling")
        self.assertTrue(Trial.limit_slow_animation)
        self.assertFalse(Trial.scaled_hostile)
        configure(Trial,"direct-swing")
        self.assertFalse(Trial.limit_slow_animation)
        self.assertTrue(Trial.scaled_hostile)

    def test_analysis_only(self):
        samples=[dict(action="a",type="example",calibration=flag,frames=n)
                 for flag,n in ((True,10),(True,12),(False,20))]
        self.assertEqual(fit(samples)["profiles"]["example"]["a"],11)

    def test_schema_guard(self):
        with self.assertRaises(ValueError):Baked(b"wrong format")
        with self.assertRaises(ValueError):Baked(b"\x06\0\0\0c02f39\xff\xff\xff\xff").vector(10)

