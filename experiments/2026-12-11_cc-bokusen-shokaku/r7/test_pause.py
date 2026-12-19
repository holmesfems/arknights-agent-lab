import unittest
from run50_pause import run

class PauseTest(unittest.TestCase):
    def test_release_is_not_motion(self):
        def moves(f,m):
            x=run((f,m,50002))
            self.assertTrue(x['win'])
            return {a['id']:a['move'] for a in x['trace'] if 249.7<a['t']<251 and 'move' in a}
        base=moves(111,111)
        short=moves(22,22)
        self.assertEqual((base[46],base[49]),(253.5,254.2))
        self.assertAlmostEqual(short[46],250+26/30)
        self.assertAlmostEqual(short[49],251+7/30)
        self.assertEqual(moves(22,111)[46],base[46])
        self.assertEqual(moves(111,22)[49],base[49])

