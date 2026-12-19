import sys,unittest
sys.path.insert(0,"g28/motion")
from ines_clock import fade,offset

class InesClock(unittest.TestCase):
    def test_persistent_edge(self):
        self.assertEqual(fade([80,152,160,158,80,81]),4)
        for x in ([155]*4,[155]*3+[79],[80]*7,[150]*3+[80,119]):
            with self.assertRaises(ValueError):fade(x)

    def test_relative_clock(self):
        a=[(i/30,i,None,((i+4)/30,None)) for i in range(13)]
        self.assertAlmostEqual(offset(a),4)
        with self.assertRaises(ValueError):offset(a[:8])
        with self.assertRaises(ValueError):offset([(0,0,None,(1,None))]+a)

