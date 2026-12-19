import sys, unittest
sys.path.insert(0,"g28/motion")
from kill_review import edges,compare

class Review(unittest.TestCase):
    def test_group_and_uncertain(self):
        c=[[i/30,i,0] for i in range(10)]
        obs=edges(c,[0]*3+[3]*4+[-1]*3)
        self.assertEqual([x["count"] for x in obs],[3])
        self.assertEqual(compare([dict(t=.2,kills=4)],obs)[0]["error"],3)
        self.assertIsNone(compare([dict(t=.2,kills=2)],obs)[0]["error"])

    def test_unstable(self):
        c=[[i/30,i,0] for i in range(7)]
        self.assertFalse(edges(c,[0,0,0,1,0,0,0]))
        with self.assertRaises(ValueError):edges(c,[3,3,3,4,4,4,4])

