import unittest
from run50_49 import run

class Fish49(unittest.TestCase):
    def test_jump_boundary(self):
        a,b=[run((52,True,45,r,15)) for r in (2,2.001)]
        self.assertEqual(a['pair'],b['pair'])
        self.assertTrue(2.0005<a['pair']['distance']<2.001)
        self.assertEqual((a['hits'],b['hits']),(4,12))
        self.assertEqual((a['leaks'][0]['id'],a['leaks'][0]['hp']),(49,53105.3))
        self.assertEqual(a['cells'][-1]['occupied'],['アスカロン'])
        self.assertEqual(b['cells'][-1]['pos'],(6,0))
        self.assertEqual((b['outcome'],b['done'],b['kills'],b['life'],b['errors'],b['leaks']),
                         ('VICTORY',71,57,1,[],[]))

