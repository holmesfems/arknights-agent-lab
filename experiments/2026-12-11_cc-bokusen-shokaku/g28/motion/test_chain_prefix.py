import sys,unittest
sys.path.insert(0,"g28/motion")
from chain_prefix import detect,np

class ChainPrefix(unittest.TestCase):
    def test_edge(self):
        refs=np.stack([np.full((5,2),j,dtype=float) for j in (10,11,12,13)])
        def row(i,n):return (i/30,i,np.full((5,16,3),n),None)
        rows=[row(i,n) for i,n in enumerate([11]*4+[12]*4+[13]*3)]
        self.assertEqual(detect(rows,refs),{12:(4/30,4),13:(8/30,8)})
        self.assertEqual(detect(rows[:7]+rows[8:],refs),{12:(4/30,4)})
        self.assertEqual(detect(rows[:8],refs),{12:(4/30,4)})
        with self.assertRaises(ValueError):detect(rows+[row(11,12)],refs)

