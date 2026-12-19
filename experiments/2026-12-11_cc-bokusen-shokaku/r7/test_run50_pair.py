import unittest
from run50_pair import start,measure,branch

class PairTests(unittest.TestCase):
    def test_release_and_miss(self):
        b=start(50002)
        self.assertIs(b.run(330,pause=245),b)
        ref=measure(branch(b,0,0),True)
        self.assertTrue(ref['win'] and ref['ok'])
        self.assertEqual(ref,measure(start(50002),True))
        self.assertEqual([e['id'] for e in ref['trace'] if e['event']=='coin_miss'],[54,55,54,55])
        for x,y in [(-8,-3),(7,11),(-8,11),(7,-3)]:
            self.assertTrue(measure(branch(b,x,y))['ok'])
        for x,y in [(-9,0),(8,0),(0,-4),(0,12)]:
            self.assertFalse(measure(branch(b,x,y))['ok'])

    def test_one_volley(self):
        a=measure(start(50002,'long'))
        self.assertFalse(a['ok'])
        self.assertEqual(sum(e['event']=='coin' for e in a['trace']),2)

