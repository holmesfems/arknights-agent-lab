import unittest
from copy import deepcopy
from goal5_run50 import Trial,squad
from ash_line import segment_hits
from contract_stats import stats
from battle import ASH,MANTRA

def battle(**model):
    b=Trial(dict(squad.inputs(),seed=0,model=model))
    b.mode='deployment'
    b.fish_cost=2
    return b

class LineTests(unittest.TestCase):
    def test_capsule(self):
        self.assertTrue(segment_hits((0,0),(3,0),(2,.9),.9))
        self.assertTrue(segment_hits((0,0),(3,0),(3.9,0),.9))
        self.assertFalse(segment_hits((0,0),(3,0),(3.91,0),.9))
        self.assertFalse(segment_hits((0,0),(0,0),(0,1),.9))

    def test_line_and_snapshot(self):
        b=battle()
        b.run(33,pause=14.7)
        self.assertEqual(b.units[ASH]['partner'][0],MANTRA)
        self.assertEqual(len(b.ash_shots),1)
        clone=deepcopy(b)
        for x in (b,clone):
            x.run(33,pause=15)
            hits=[e for e in x.log if e['event']=='hit' and e['source']==ASH]
            self.assertEqual([e['target'] for e in hits],[3,4])
            self.assertEqual(hits[-1]['amount'],157.56)
            self.assertFalse(x.ash_shots)
            self.assertTrue(any(e['event']=='attack' and e['name']==MANTRA for e in x.log))
        self.assertEqual(b.log,clone.log)

    def test_refresh_and_expiry(self):
        b=battle()
        b.run(33,pause=16.1)
        e=b.enemies[4]
        self.assertAlmostEqual(e['ash_until'],18)
        e['fragile']=.4
        def damage(kind):
            hp=e['hp']
            b.hit(ASH,e,100,kind)
            return round(hp-e['hp'],2)
        self.assertEqual(damage('arts'),50.4)
        self.assertEqual(damage('element'),100)
        e['fragile']=0
        self.assertEqual(damage('true'),130)
        self.assertEqual(damage('arts'),46.8)
        b.t=e['ash_until']
        self.assertEqual(damage('arts'),36)

    def test_transfer(self):
        b=battle()
        b.run(33,pause=14.7)
        b.dp=50
        a=dict(op='device',value='SnowEye',pos=[6,1],cost=19)
        b.action(a)
        self.assertEqual(b.units[ASH]['partner'][0],'サイラッハ')
        self.assertEqual(b.dp,40)
        with self.assertRaises(ValueError):b.action(a)
        b.remove('サイラッハ','retreat')
        self.assertIsNone(b._partner(b.units[ASH]))

    def test_orders(self):
        keys={v['name']:k for k,v in squad.DATA['enemies'].items()}
        self.assertEqual([stats(keys['旺財'],o,'add')['defense'] for o in
                         ('percent_first','global_first','flat_first')],[1760,1920,2160])
        self.assertEqual([stats(keys['抜山'],'flat_first',s)['atk'] for s in
                         ('add','grouped','multiply')],[2320,3040,3405])
        self.assertEqual(stats(keys['浪裏玄跳'],'flat_first','multiply')['atk'],4928)
        for order,amount in [('percent_first',88.48),('flat_first',32.48)]:
            b=battle(defense_order=order)
            b.run(20,pause=18.2)
            hits=[x for x in b.log if x['event']=='hit' and x['source']=='イネス' and x['target']==1]
            self.assertEqual([x['amount'] for x in hits[1:]],[amount]*9)

