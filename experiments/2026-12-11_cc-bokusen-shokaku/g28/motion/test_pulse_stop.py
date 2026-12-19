from pulse_stop import onset
import unittest

class Stop(unittest.TestCase):
    def test_stationary(self):
        rows=[(i/30,i,None,[(60,max(72,80-2*i),10,4)]) for i in range(13)]
        self.assertEqual(onset(rows)["image"],4)
        self.assertIsNone(onset(rows[0:7]+rows[8:]))
        self.assertIsNone(onset(rows[:-1]))

