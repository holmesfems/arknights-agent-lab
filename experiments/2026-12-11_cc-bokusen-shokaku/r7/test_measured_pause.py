import unittest
from model import Model,r6
from run50 import make

class MeasuredPause(unittest.TestCase):
    def test_species_and_same_attack(self):
        seen=set()
        for b in (make(),Model(r6.read(r6.HERE/'plans/bridge.json'))):
            b.run(210)
            names={x['id']:x['name'] for x in b.log if x['event']=='spawn'}
            for x in b.log:
                if x['event']=='cancel':
                    n=names[x['id']]
                    seen.add(n)
                    dt=30*(x['resume']-x['t'])
                    if n=='旺財':
                        self.assertTrue(abs(dt-19)<1e-4 or abs(dt-111)<1e-4, dt)
                    else:
                        self.assertAlmostEqual(dt,15 if n in ('抜山','浪裏玄跳') else 111,places=4)
            self.assertEqual(b.cfg['cancel_pause'],3.7)
        self.assertTrue({'抜山','浪裏玄跳','挟潮・来'}<=seen)

    def test_override(self):
        p=r6.read(r6.HERE/'plans/bridge.json')
        for bad in (-1,True,1.5):
            with self.assertRaises(ValueError):
                Model(p,enemy_cancel_f={'抜山':bad})
        explicit=dict(p,model=dict(p.get('model',{}),cancel_pause=.6))
        self.assertEqual(Model(explicit).enemy_cancel_f,{})
        b=Model(explicit,enemy_cancel_f={'抜山':16})
        b.run(210)
        names={x['id']:x['name'] for x in b.log if x['event']=='spawn'}
        self.assertEqual({round((x['resume']-x['t'])*30) for x in b.log if x['event']=='cancel'
                        and names[x['id']]=='抜山'},{16})
        self.assertEqual(b.cfg['cancel_pause'],.6)

