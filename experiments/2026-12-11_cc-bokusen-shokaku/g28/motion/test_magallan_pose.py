import unittest
import numpy as np
from magallan_pose import pose

class Pose(unittest.TestCase):
    def test_independent_onset(self):
        im=np.random.default_rng(11).integers(0,255,(112,130,3),dtype=np.uint8)
        for delay in (12,19,20,23):
            frames={i:np.roll(im,-min(12,max(0,(i-27+delay+1)*2)),axis=1) for i in range(28)}
            self.assertEqual(pose(frames,27)["frames"],delay)
            del frames[8]
            self.assertIsNone(pose(frames,27))
        self.assertIsNone(pose(dict.fromkeys(range(28),im),27))

