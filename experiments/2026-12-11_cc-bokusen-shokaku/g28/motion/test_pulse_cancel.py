import unittest
from pulse_cancel import groups,track

class PulseCancel(unittest.TestCase):
    def test_flash_duration_and_gaps(self):
        points=[(i/30,i,None,n) for i,n in enumerate([0,600,0,800,600,400,0,800,450,200])]
        g=groups(points)
        self.assertEqual([(r["frame"],r["length"]) for r in g],[(3,3),(7,3)])

    def test_stop(self):
        seq=[(83.5+i/30,i,None,[(610,400,40,4),(630,396 if i<32 else 380,80,4)]) for i in range(60)]
        self.assertEqual(track(seq)["stop"],seq[32][0])
        with self.assertRaises(ValueError):track([(t,i,None,[b[0],(630,396,80,4)]) for t,i,_,b in seq])

