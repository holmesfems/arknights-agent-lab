import unittest
from copy import deepcopy
from random import Random
from model import recall_order
from run50 import Run50,squad

class RecallTest(unittest.TestCase):
    def test_first_contact_and_ties(self):
        es=[dict(id=i,pos=p) for i,p in enumerate([(0,0),(.5,0),(2,1),(2.5,0),(4,0),(-2,0),(2,2)])]
        def order(seed):
            return [e['id'] for d,e in recall_order((0,0),(3,0),es,1,Random(seed))]
        self.assertEqual({tuple(order(s)[:2]) for s in range(20)},{(0,1),(1,0)})
        self.assertEqual(order(0)[2:],[3,2,4])
        self.assertEqual(order(1),order(1))

    def test_zero_path_and_cap(self):
        es=[dict(id=i,pos=(0,0)) for i in range(9)]
        es.append(dict(id=9,pos=(2,0)))
        hits=recall_order((0,0),(0,0),es,1,Random(1))
        self.assertEqual(len(hits),6)
        self.assertTrue(all(d==0 and e['id']<9 for d,e in hits))

    def test_in_flight_copy(self):
        plan=dict(squad.inputs(),seed=0,model=dict(recall_flight=True))
        b=Run50(plan)
        b.run(330,pause=8.44)
        self.assertEqual(len(b.flying_shadows),1)
        self.assertEqual(len(b.flying_shadows[0]['seen']),2)
        other=deepcopy(b)
        for sim in (b,other):
            sim.run(330,pause=10)
            self.assertFalse(sim.flying_shadows)
        self.assertEqual(b.log,other.log)
        rows=[x for x in b.log if x['event']=='recall_hit']
        self.assertEqual([r['stacks'] for r in rows],[0,1,2,3])
        deploy=next(e['t'] for e in plan['events'] if e.get('name')=='イネス' and e['t']>0)
        self.assertAlmostEqual(rows[0]['t']-deploy,1/30,places=6)
        self.assertAlmostEqual(rows[2]['t']-deploy,3/30,places=6)
        self.assertEqual(rows[0]['t'],rows[1]['t'])
        self.assertLess(rows[1]['t'],rows[2]['t'])
        self.assertLess(rows[2]['t'],rows[3]['t'])

    def test_shared_body_radius(self):
        # The reach sensitivity for operator tiles must not resize the shadow.
        from model import ENEMY_BODY_RADIUS, SHADOW_RADIUS
        r=ENEMY_BODY_RADIUS+SHADOW_RADIUS
        self.assertAlmostEqual(r,1.5)
        targets=[dict(id=i,pos=(0,y)) for i,y in enumerate((1.5,1.50001))]
        self.assertEqual([e['id'] for _,e in recall_order((0,0),(1,0),targets,r,Random(0))],[0])
        for reach in (.1,.3):
            b=Run50(dict(squad.inputs(),model=dict(reach=reach)))
            b.run(330,pause=10)
            self.assertAlmostEqual([x['distance'] for x in b.log if x['event']=='recall_hit'][2],
                                   2**.5-.5,places=6)

    def test_replay(self):
        plan=dict(squad.inputs(),seed=0)
        b=Run50(plan)
        b.run(330,pause=7)
        copy=deepcopy(b)
        def evaluate(x):
            x.run(330,pause=10)
            return [r for r in x.log if r['event']=='recall_hit']
        rows=evaluate(b)
        self.assertEqual(rows,evaluate(copy))
        self.assertEqual([r['stacks'] for r in rows],[0,1,2,3])
        self.assertEqual([r['power'] for r in rows],[1752.4,1872.4,1992.4,2112.4])
        self.assertEqual(evaluate(Run50(dict(plan,model=dict(recall_chain=False)))),[])

