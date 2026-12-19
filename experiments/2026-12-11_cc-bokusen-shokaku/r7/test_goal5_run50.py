import unittest
from goal5_run50 import observations,replay,read,DEST,Trial,squad,gaps

class Goal5Run50(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run0=replay(('deployment',0,False,True))

    def test_steps(self):
        rows=observations()
        self.assertEqual((len(rows),sum(o['action'] for o in rows)),(120,71))
        self.assertEqual(len({o['key'] for o in rows}),120)
        r=self.run0['rows']
        self.assertEqual([o['pred']['slots'] for o in r[4:6]],[4,3])
        self.assertEqual([o['pred']['slots'] for o in r[33:35]],[1,0])

    def test_initial_shadow_slot(self):
        plan=squad.inputs()
        first,shadow=plan['events'][:2]
        b=Trial(plan)
        b.action(first)
        b.action(shadow)
        self.assertEqual(b.slots(),3)
        b.t=29/30
        self.assertEqual(b.slots(),3)
        b.t=1
        self.assertEqual(b.slots(),4)
        self.assertEqual(b.beacon,tuple(shadow['pos']))
        self.assertEqual([o['pred']['slots'] for o in self.run0['rows'][:3]],[4,3,4])

    def test_shadow_limit_and_legacy(self):
        plan=squad.inputs()
        first,shadow=plan['events'][:2]
        b=Trial(plan)
        b.limit=1
        b.action(shadow)
        with self.assertRaisesRegex(ValueError,'slots'):
            b.action(first)
        b.t=1
        b.action(first)
        with self.assertRaisesRegex(ValueError,'slots'):
            full = Trial(plan)
            full.limit=0
            full.action(shadow)
        old=Trial(dict(plan,model={'shadow_seconds':0}))
        old.action(shadow)
        self.assertEqual(old.slots(),old.limit)

    def test_hud(self):
        edges=read(DEST/'hud.json')
        self.assertEqual([e['n'] for e in edges],list(range(1,58)))
        self.assertEqual(len({x['frame'] for x in edges}),53)
        self.assertTrue(all(a['hi']<=b['hi'] for a,b in zip(edges,edges[1:])))
        self.assertEqual(edges[-1]['hi'],310.422)

    def test_no_repair(self):
        b=Trial(dict(squad.inputs(),seed=0));b.mode='deployment';b.fish_cost=2
        result=b.run(330)
        r=self.run0
        self.assertEqual((b.t,b.done,b.kills,result['outcome']),(r['score']['stop'],r['score']['done'],r['score']['kills'],r['score']['outcome']))
        self.assertEqual(b.log,[x for x in r['events'] if x['event']!='stage'])
        self.assertTrue(all(not x['pred'] for x in r['rows'] if x['t']>b.t))
        self.assertTrue(all(x['delta'] is None for x in r['edges'][b.kills:]))

    def test_recovery(self):
        rows=[dict(delta={'dp':d},t=i) for i,d in enumerate([0,2,-3,0,1])]
        self.assertEqual(gaps(rows,'dp'),[dict(first=1,t=1,peak=-3,recovery=3),dict(first=4,t=4,peak=1,recovery=None)])

    def test_diagnostic(self):
        from model import before_accuracy
        r=replay(('floor',0,True,True))
        self.assertFalse(r['score']['victory'])
        self.assertEqual((r['score']['observed'],r['score']['done'],r['score']['kills']),(120,71,57))
        self.assertFalse(r['score']['leaks'] or r['score']['errors'])
        prior=replay(('floor',0,True,True,0,before_accuracy({})['model']))
        self.assertFalse(prior['score']['victory'])
        self.assertEqual(prior['score']['observed'],118)
        self.assertTrue(prior['score']['leaks'])
        self.assertEqual(len(r['edges']),57)

