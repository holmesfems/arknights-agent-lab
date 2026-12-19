import unittest
from goal5_opening import run
from goal5_run50 import Trial,squad
from copy import deepcopy

class Opening(unittest.TestCase):
    def test_adopted_and_pending(self):
        b=Trial(squad.inputs())
        b.mode='deployment'
        b.fish_cost=2
        b.run(33,pause=12.751)
        self.assertEqual(b.dp,-4)
        self.assertEqual(b.ash_pending,(12.75+1/30,1))
        self.assertEqual(b.ines_wait_f,38)
        fork=deepcopy(b)
        for x in (b,fork):
            x.run(33,pause=12.78)
            self.assertEqual(x.dp,-4)
            x.run(33,pause=12.81)
            self.assertEqual(x.dp,-3)
            self.assertIsNone(x.ash_pending)
        self.assertEqual(b.log,fork.log)
        old=Trial(dict(squad.inputs(),model=dict(ines_wait_f=0,ash_defer=False)))
        old.mode='deployment'
        old.fish_cost=2
        old.run(33,pause=12.751)
        self.assertEqual(old.dp,-1)

    def test_clocks(self):
        baseline,delay,both=[run(x) for x in [(50,0,0),(50,0,38),(50,0,38,True)]]
        self.assertTrue(all(not r['errors'] for r in (baseline,delay,both)))
        self.assertEqual([r['matched'] for r in (baseline,delay,both)],[15,25,27])
        self.assertEqual(both['matched'],both['n'])
        self.assertEqual(len(delay['normal']),9)
        self.assertEqual(delay['normal'],both['normal'])
        def shadow(r):return [x for x in r['trace'] if x['event']=='recall_hit']
        self.assertEqual(len(shadow(baseline)),4)
        self.assertEqual(shadow(baseline),shadow(both))
        self.assertEqual(baseline['kills'][:3],both['kills'][:3])
        self.assertGreater(delay['hp'][24.36]['1'],baseline['hp'][24.36]['1'])
        self.assertNotIn('4',delay['hp'][24.36])
        self.assertNotIn('4',baseline['hp'][24.36])

