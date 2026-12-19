import unittest
from model import before_joint,Model,compile_schedule,schedule,snapshot,sweep,r6,OUT

class TestR7(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(len(schedule()),57)
        self.assertEqual([s['delay_F'] for s in schedule() if s['origin']=='fish'][:3],[30,38,47])
        self.assertEqual([s['t'] for s in r6.DATA['spawns'] if s['origin']=='fish'][:3],[102,127,152])

    def test_tie_and_exemption(self):
        rows=[dict(t=t,route=i,origin=k) for i,(t,k) in enumerate([(1,'fish'),(1,'base'),(4,'base')])]
        groups=[[dict(route=i,times=[s['t']],preview=i==2) for i,s in enumerate(rows)]]
        self.assertEqual([s['delay_F'] for s in compile_schedule(rows,groups)],[1,1,3])

    def test_branches(self):
        p=r6.read(r6.HERE/'plans/bridge.json')
        updated=Model(p)
        updated.run(210)
        self.assertEqual((updated.errors[0]['t'],updated.errors[0]['reason']),(151.76,'absent'))
        self.assertEqual(snapshot(p,102,210).fork(p).run(210),Model(p).run(210))
        r6plan=p
        p=before_joint(p)
        current=Model(p,legacy_coins=True)
        current.run(210)
        self.assertEqual(current.cfg['trago_potential'],2)
        legacy=Model(p,heal_on_burst=False,legacy_jumps=True,legacy_coins=True)
        legacy.run(210)
        self.assertEqual(legacy.leaks[0]['hp'],40.7)
        prior=Model(p,legacy_jumps=True,legacy_coins=True)
        prior.run(210)
        self.assertEqual((prior.leaks[0]['name'],prior.leaks[0]['t']),('浪裏玄跳',169.0))
        self.assertEqual((current.leaks[0]['name'],current.leaks[0]['t']),('浪裏玄跳',170.0))
        self.assertEqual(snapshot(p,102,210).fork(p).run(210),Model(p).run(210))
        # Keep the historical late-game branch coverage.
        p={**p,'model':{**p.get('model',{}),'trago_potential':3}}
        b=Model(p,legacy_coins=True)
        self.assertEqual(b.cfg['gate_delay'],0)
        self.assertEqual(r6.Model(dict(r6plan,model=dict(r6plan.get('model',{}),trago_potential=3))).cfg['gate_delay'],.3)
        full=b.run(210)
        for t in (102,103,103.0333333,140.31):
            branch=snapshot(p,t,210,legacy_coins=True).fork(p)
            self.assertEqual(branch.run(210),full)
        i=next(i for i,a in enumerate(p['events']) if a['t']==154.44)
        center=sweep(p,[i],1,210,120,legacy_coins=True)['rows'][1]
        self.assertTrue(center['gate_live'])
        self.assertEqual((center['status'],center['through']),(full['outcome'],b.t))

    def test_experimental_equivalence(self):
        from model import before_accuracy
        for name,results in r6.read(OUT.parent/'g5/transfer_17.json').items():
            file='inputs/'+name+'.json'
            p=r6.read((OUT if (OUT/file).exists() else r6.HERE)/file)
            m=Model(before_accuracy({**p,'model':{**p.get('model',{}),'soldier_wait_f':0,'trago_potential':3}}),True,ordered_stones=False,legacy_jumps=True,legacy_coins=True)
            m.run(175)
            self.assertEqual([m.leaks[0]['t'],m.leaks[0]['name']],results['0']['diagnostic_leak'][0])

if __name__=='__main__':
    unittest.main()

