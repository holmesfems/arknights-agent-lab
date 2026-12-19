import sys
import unittest
from types import SimpleNamespace
sys.path.insert(0, "g28/motion")
from retain_window import clusters
from retain_audit import Retention, f


class RetentionChecks(unittest.TestCase):
    def test_cue_requires_consecutive_video_frames(self):
        rows = [(1,0,800),(3,1,400),(4,1,500),(5,2,399),(6,3,550)]
        self.assertEqual(clusters(rows), [rows[1:3]])

    def test_retention_preserves_rng_and_reads_current_skill(self):
        import random
        actor = {"p": {"retain": 0}}
        sim = SimpleNamespace(t=2, units={f.battle.MANTRA:actor})
        stream = Retention(sim, 2)
        reference = random.Random(2)
        self.assertEqual(stream.random(), reference.random())
        sim.t = 3
        actor["p"] = {"retain": 1}
        self.assertEqual(stream.random(), reference.random())
        self.assertEqual(stream.draws, [(2,0,False),(3,1,True)])


if __name__ == "__main__":
    unittest.main()
