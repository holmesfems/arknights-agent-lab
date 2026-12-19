import unittest
from utility_sync import bounds
from align import fit

class ClockAudit(unittest.TestCase):
    def test_bounds_are_independent_of_readiness(self):
        x,y=85.41621621621621,94.38558558558559
        self.assertEqual(bounds(x,y),[268,270])
        self.assertEqual(fit(85.48,94.34,x,y,9),(85.4,94.4))

    def test_missing_gauge(self):
        self.assertIsNone(bounds(None,94.34))
        self.assertIsNone(fit(85.48,94.34,None,94.34,9))

    def test_impossible_ready(self):
        self.assertLess(bounds(85.5,94.3)[1],270)
        self.assertIsNone(fit(85.5,94.3,85.5,94.3,9))

