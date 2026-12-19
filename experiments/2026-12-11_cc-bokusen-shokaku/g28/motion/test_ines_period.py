import unittest
from viewer import f,simulate
from modes import configure


class InesPeriod(unittest.TestCase):
    def cycles(self,mode):
        r=simulate(f.build(5),42,mode)
        self.assertFalse(r["errors"])
        events=[x for x in r["log"] if x.get("name")==f.battle.INES]
        return [(x["ready"]-x["t"])*30 for x in events if x["event"]=="cycle"]

    def test_before_stack(self):
        nearest=self.cycles("direct-nearest")
        up=self.cycles("direct-interval")
        self.assertEqual(list(map(round,nearest[:5])),[28,26,25,23,22])
        self.assertEqual(list(map(round,up[:5])),[28,27,25,24,23])
        for n in nearest+up:
            self.assertAlmostEqual(round(n),n,places=4)

    def test_unrounded(self):
        self.assertAlmostEqual(self.cycles("direct-carry")[0],3000/108,places=4)

    def test_reset(self):
        class Trial(f.Base):pass
        for mode in ("direct-nearest","direct-interval","direct-carry"):
            configure(Trial,mode)
            self.assertTrue(Trial.retry_lost_aim)
            self.assertTrue(Trial.ines_split_motion)
            configure(Trial,"direct-ines")
            self.assertIsNone(Trial.ines_period)

