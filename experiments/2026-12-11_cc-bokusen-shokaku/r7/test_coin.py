import unittest
from run50_coin import evaluate
from run50_validate import verify
from run50 import make, replay

class AdoptionTests(unittest.TestCase):
    def test_default(self):
        b=make()
        self.assertFalse(b.cfg['jump_in_area'])
        self.assertEqual(b.cfg['jump_priority'],0)
        self.assertTrue(b.release_on_death)
        b.run(330)
        self.assertEqual((b.kills,b.done,b.life),(57,71,1))
        self.assertGreater(b.t,305)
        self.assertEqual([(x['id'],x['sent']) for x in b.log
                          if x['event']=='death_jumps' and x['id']==21],[(21,2)])

    def test_failures(self):
        for seed,op,victim in [(16,'retreat','イネス'),(0,'skill','トラゴーディア')]:
            r=evaluate(('control',seed))
            self.assertEqual(r['errors'][0]['action']['op'],op)
            self.assertEqual(r['last'][-1],victim)
            self.assertTrue(any(x['target']==victim and x['hp']==0 and x['source']==31
                                for x in r['trace'] if x['event']=='hit'))

    def test_hold(self):
        r=verify(50002)
        self.assertTrue(r['strict'])
        self.assertTrue(r['success171'])
        self.assertEqual((r['done'],r['kills'],r['life']),(71,57,1))

