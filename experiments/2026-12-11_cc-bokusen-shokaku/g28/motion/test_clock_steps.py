import sys,unittest
sys.path.insert(0,"g28/motion")
from clock_steps import steps

class ClockSteps(unittest.TestCase):
    def test_adjacent(self):
        rows=[dict(id="a",game_t=1),dict(id="b",game_t=2,gauge_s=1.16),
              dict(id="c",game_t=3,gauge_s=1.9),dict(id="d",game_t=4)]
        self.assertEqual(steps(rows,"a","a"),[("a","b",.16)])
        self.assertEqual(steps(rows,"a","b"),[("a","b",.16),("b","c",-.1)])
        self.assertEqual(steps(rows,"b","c"),[("b","c",-.1)])
        self.assertEqual(steps(rows,"c","c"),[])
        with self.assertRaises(ValueError):steps(rows,"c","b")
        with self.assertRaises(ValueError):steps(rows,"a","d")

