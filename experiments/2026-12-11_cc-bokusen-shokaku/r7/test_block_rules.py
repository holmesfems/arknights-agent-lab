import math
import unittest
from model import Model,r6
from block_rules import landing,bucket,route_score,BlockRules
from run50 import Run50,squad

class RulesTest(unittest.TestCase):
    def test_radius(self):
        for mode in ('off','multi','inner'):
            self.assertEqual(landing((0,0),(0,0),[(0,.5)],mode),(0,0))
        self.assertEqual(landing((0,0),(0,.2),[],'inner'),(0,.5))
        self.assertEqual(landing((0,0),(0,.2),[],'off'),(0,.2))
        # A neighbour at distance .2 does not trigger a correction by itself.
        self.assertEqual(landing((0,0),(0,.2),[(.2,.5)],'inner'),(0,.5))
        p=(7,.698)
        self.assertEqual(landing((7,0),p,[(7,.694)],'inner'),p)
        x,y=landing((7,0),p,[(7,.694)],'multi')
        self.assertAlmostEqual(x,6.80773684)
        self.assertAlmostEqual(y,.67099842)
        self.assertAlmostEqual(math.hypot(x-7,y),.698)
        # A second neighbour can reverse the direction of the correction.
        self.assertGreater(landing((0,0),(0,.2),[(0,.5),(-.2,.5)],'inner')[0],0)

    def test_sort(self):
        self.assertEqual(bucket(4.694),bucket(4.698))
        self.assertLess(bucket(4.699),bucket(4.701))
        self.assertLess(bucket(.01),bucket(.02))
        self.assertEqual(bucket(4.7),4.7)
        class Sink:
            def attack(self,u):
                self.order=sorted(self.visible(),key=lambda e:(e['remaining'],e['id']))
                raise RuntimeError
        class Dummy(BlockRules,Sink):
            def __init__(self):
                self.t=1
                self.aggro_bins=True
                self.project_route=False
                self.items=[dict(id=9,remaining=4.698),dict(id=2,remaining=4.694)]
            def visible(self):return self.items
        b=Dummy()
        with self.assertRaises(RuntimeError):
            b.attack(dict(next=0,p=dict(type='arts')))
        self.assertEqual(b.order,b.items)
        self.assertEqual([e['remaining'] for e in b.items],[4.698,4.694])

    def test_projection(self):
        e=dict(pos=(7,.694),_steps=[('MOVE',(4,-1))],_done=-1,
               _path=[('MOVE',(7,0),None)],air=False,remaining=99)
        self.assertAlmostEqual(route_score(e,frozenset()),4.694)
        e['pos']=(7,1.2)
        self.assertAlmostEqual(route_score(e,frozenset()),5.2)
        e['pos']=(7,1)
        e['_steps']=[('MOVE',(7,0)),('DISAPPEAR',None),('APPEAR_AT_POS',(5,0)),('MOVE',(4,-1))]
        self.assertEqual(route_score(e,frozenset()),3)
        e['pos']=(100,100)
        self.assertEqual(route_score(e,frozenset()),math.dist(e['pos'],(7,0)))

    def test_flags(self):
        p=r6.read(r6.HERE/'plans/bridge.json')
        for args in (dict(block_offset='bad'),dict(project_route=1),dict(aggro_bins='False')):
            with self.assertRaises(ValueError):Model(p,**args)
        self.assertEqual(Model(p).block_offset,'off')
        plan=dict(p,model=dict(p.get('model',{}),aggro_bins=True))
        self.assertFalse(Model(plan,aggro_bins=False).aggro_bins)
        self.assertTrue(Model(plan).aggro_bins)

    def test_resume_in_motion(self):
        from model import before_accuracy
        p=before_accuracy(dict(squad.inputs(),seed=0,model=dict(block_offset='multi',aggro_bins=True,project_route=True)))
        b=Run50(p)
        b.run(117,pause=104.58)
        e=b.enemies[15]
        self.assertIn('_offset',e)
        self.assertAlmostEqual(e['pos'][0],(7+6.80773684)/2,places=5)
        fork=b.fork(b.plan)
        b.run(117,pause=105)
        self.assertNotIn('_offset',e)
        self.assertAlmostEqual(e['pos'][0],6.80773684,places=5)
        self.assertIn('_offset',fork.enemies[15])
        self.assertEqual(fork.run(117),Run50(p).run(117))
        self.assertEqual(b.run(117),Run50(p).run(117))
