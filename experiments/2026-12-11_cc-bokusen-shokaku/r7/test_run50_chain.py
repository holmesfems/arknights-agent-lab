import unittest
from run50_chain_eval import CORE, SPEC, evaluate

def replay(flags):
    return evaluate((flags,16,'floor',0),True)

class ChainTests(unittest.TestCase):
    def test_reference_and_windup(self):
        base=replay(())
        self.assertEqual(base['fly'],[None,114.1333333,None])
        self.assertEqual(base['slows'],[117.7333333,119.3666667])
        self.assertEqual(base['leak'][0]['id'],18)
        retarget=replay(('retarget',))
        self.assertTrue(any(x['old']==16 and x['new']==18 for x in retarget['reaim']))
        self.assertAlmostEqual(retarget['slows'][0],116.0666667)

    def test_death_release(self):
        a=replay(CORE)
        self.assertEqual(a['kills'],21)
        self.assertEqual(a['fly'],[114.3333333,114.1333333,114.5333333])
        self.assertEqual(a['fish'],[122.6333333,131.5])
        self.assertEqual(a['leak'],[])
        self.assertEqual(a['errors'],[])
        self.assertEqual(sum(x['src']==20 and x['dst']==23 and x['reason']=='death'
                             for x in a['jumps']),2)
        self.assertIsNone(replay(('nearest','outside','exit'))['fly'][2])

    def test_distance_and_tile(self):
        a=replay(SPEC)
        self.assertEqual(a['fly'],[114.8666667,114.4,115.3])
        self.assertEqual(a['leak'][0]['id'],18)
        self.assertTrue(any(x['event']=='paralyze' and x['t']==112.02 for x in a['log']))
        self.assertFalse(any(x['event']=='paralyze' and x['t']==112.43 and x['id']==66
                             for x in a['log']))

