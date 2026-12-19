import unittest
from engine import *
from time import perf_counter

class Checks(unittest.TestCase):
    def setUp(self):
        self.p=read(HERE/'inputs/G3A10.json')

    def test_same(self):
        for opts in ({},{'delay':8,'reverse':True}):
            start=perf_counter()
            result=Model(self.p,**opts).run(210)
            reference=perf_counter()-start
            for t in (99.99,100.31,105,107.4,108,139.99,140.01,140.31,151.6):
                base=snapshot(self.p,t,210,**opts)
                start=perf_counter()
                branch=base.fork(self.p)
                restored=branch.run(210)
                elapsed=perf_counter()-start
                self.assertTrue(result==restored,(t,[k for k in result if result[k]!=restored[k]]))
                self.assertIs(branch.stage.drone_tiles,branch.drones)
                self.assertEqual(base.t<t,True)
                if t in (105,139.99,140.31,151.6):
                    print('cut',t,opts,round(reference,4),round(elapsed,4),len(base.stage.swimmers),
                          len(base.windups),len(base.pending),len(base.coins_in_flight))
    def test_branch(self):
        base=snapshot(self.p,104,210)
        p=deepcopy(self.p)
        for a in p['events']:
            if a['t']>104:a['t']+=.0333333
        self.assertTrue(base.fork(p).run(210)==Model(p).run(210))
        p['events'][0]['t']=.01
        with self.assertRaises(ValueError):base.fork(p)

    def test_reference(self):
        for m in ('field','r5'):
            b=mechanics.install(m)(self.p,False)
            r=b.run(210,[],30)
            s=Model(self.p,variant=m).run(210)
            self.assertTrue(r==s,[k for k in r if r[k]!=s[k]])
        replay.install()

    def test_intervals(self):
        from search import intervals,shifted
        self.assertEqual(intervals([-4,-3,1,2])["nearest"],[1,2])
        self.assertIsNone(intervals([])["center"])
        self.assertIsNone(shifted(self.p,{0:-1}))
        self.assertEqual(intervals([-2,0,1,5])["center"],[0,1])

    def test_records(self):
        obs=read(HERE/'logs/G3A12.json')['stream']
        pair=[x for x in obs if x['id']=='lower154']
        self.assertEqual([x['status'] for x in pair],['failed','logged'])
        self.assertEqual(pair[1]['intended']['pos'],[7,0])
        self.assertEqual(pair[0]['t'],pair[1]['t'])
        self.assertEqual(read(HERE/'inputs/G3A05.json')['events'][-2]['value'],'Drone')
        self.assertEqual(self.p['events'][29]['pos'],[7,3])
        for path in (HERE/'inputs').glob('*.json'):
            q=read(path)
            self.assertEqual(len(q['loadout']),7)
            ts=[a['t'] for a in q['events']]
            self.assertEqual(ts,sorted(ts))
            self.assertEqual(len(q['events']),sum('event' in x for x in read(HERE/'logs'/path.name)['stream']))

    def test_denied(self):
        q=read(HERE/'inputs/G3A02.json')
        q['events'].append(read(HERE/'logs/G3A02.json')['stream'][-1]['intended'])
        for shape,result in [('base',True),('radius',False),('tile',False)]:
            b=Model(q,shape=shape)
            r=b.run(42.83)
            self.assertAlmostEqual(b.checks[-1]['ground'][0][0],.3485,4)
            self.assertEqual(r['complete'],result)
            self.assertNotEqual(r['outcome'],'VICTORY')

    def test_latency(self):
        for delay in (7,8):
            b=Model(self.p,delay=delay)
            b.run(45)
            c=b.checks[0]
            self.assertTrue(delay-1e-4 <= (c['generated']-c['t'])*30 <= delay+1.01)
            for row in b.log:
                if row['event']=='stone_link' and row['t']==c['generated']:
                    self.assertAlmostEqual((row['ready']-c['t'])*30,44 if row['manual'] else 42,4)

if __name__=='__main__':unittest.main()

