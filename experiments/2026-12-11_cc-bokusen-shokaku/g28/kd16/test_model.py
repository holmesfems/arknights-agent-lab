import json,sys,unittest
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
import replay,shoal,regress
from battle_stage import HEAVY
from battle import WANG
class Wang(unittest.TestCase):
    def setUp(self):
        replay.install()
        self.r=regress.Rules()
        self.r.setUp()
        self.b=self.r.b
    def test_pair(self):
        for hz in (30,60):
            result=shoal.simulate(shoal.load(str(here.parent/'plans/pair.json')),31,hz=hz)
            hits=[round((e['t']-28)*30) for e in result['log'] if e['event']=='stone']
            self.assertEqual(hits,[42,44])
            for row in json.loads((here/'gauge.json').read_text('utf8')):
                self.assertEqual(row['elapsed'][1:],hits)
    def test_remove(self):
        result=shoal.simulate(shoal.load(str(here.parent/'plans/single.json')),31,hz=30)
        self.assertEqual([e['pos'] for e in result['log'] if e['event']=='stone'],[(9,5)])
    def test_ground_and_air(self):
        for air in (False,True):
            for n,speed in enumerate([.5,.25,.05,.05,.05]):
                self.setUp()
                e=self.r.add(7,HEAVY,(5,0))
                e.update(air=air,_speed=.5,stone_slows=[6]*n,_path=[('MOVE',(4,0),None)],_wait=0)
                self.b.t=.1
                self.b.advance(.1)
                self.assertAlmostEqual(5-e['pos'][0],speed*.1)
    def test_ready_and_expiry(self):
        b=self.b
        b.create(WANG,(1,1),'right',b.spec[WANG][0])
        e=self.r.add(7,HEAVY,(4,3))
        e['hp']=100000
        for t in (2,6):
            b.stones[4,3]={0:2}
            b.ready_at[4,3]=t-1
            b.t=t
            b.stones_fire()
            self.assertNotIn((4,3),b.stones)
        self.assertEqual(e['stone_slows'],[8,12])
        for t,expected in [(8.1,[12]),(12.1,[])]:
            b.t=t
            b.advance(.1)
            self.assertEqual(e['stone_slows'],expected)
    def place(self):
        b=self.b
        b.create(WANG,(1,1),'right',b.spec[WANG][0])
        b.stock=3
        b.dp=50
        b.device(dict(value='Stone',pos=[9,5],cost=2))
        return b

    def test_observed_phases(self):
        for row in json.loads((here/'period.json').read_text('utf8'))['rows']:
            self.setUp()
            b=self.place()
            for q,(start,manual) in list(b.placed.items()):
                target=row['manual' if manual else 'auto']
                e=self.r.add(7 if manual else 8,HEAVY,q)
                e.update(hp=100000,arrival=target-1)
            for f in range(max(row['manual'],row['auto'])+1):
                b.t=f/30
                for e in b.enemies.values():
                    e['hidden']=f<e['arrival']
                b.stones_fire()
            hits={e['manual']:round(e['t']*30) for e in b.log if e['event']=='stone'}
            self.assertEqual(hits,{True:row['manual'],False:row['auto']})
            self.assertFalse(b.period or b.placed or b.ready_at)

    def test_simultaneous_damage_and_reuse(self):
        b=self.place()
        for i,q in enumerate(b.placed,7):
            self.r.add(i,HEAVY,q).update(hp=100000,hidden=True)
        for f in range(51):
            b.t=f/30
            for e in b.enemies.values():
                e['hidden']=f<48
            b.stones_fire()
        hits=[e for e in b.log if e['event']=='hit' and 'stone_pos' in e]
        self.assertEqual(len(hits),4)
        for h in hits:
            self.assertEqual(h['t'],50/30)
            self.assertGreater(h['amount'],0)
            self.assertEqual(h['damage_display'],not h['manual'])
        self.assertEqual(sum(h['damage_display'] for h in hits),2)
        for e in b.enemies.values():
            self.assertEqual(len(e['stone_slows']),2)
            e['hidden']=True
        b.t=4.1
        b.device(dict(value='Stone',pos=[9,5],cost=2))
        self.assertAlmostEqual(b.ready_at[9,5],4.1+44/30)
        b.remove(WANG,'retreat')
        self.assertFalse(b.period or b.placed or b.ready_at)

    def test_early_link(self):
        b=self.place()
        old=b.ready_at.copy()
        b.t=4.1
        b.device(dict(value='Stone',pos=[8,5],cost=2))
        self.assertAlmostEqual(b.ready_at[8,5],4.1+32/30)
        for q,t in old.items():
            self.assertEqual(b.ready_at[q],t)

    def test_legacy(self):
        replay.install(legacy=True)
        self.assertEqual(shoal.engine.MODEL['stone_layers'],2)
        replay.install()
        self.assertEqual(shoal.engine.MODEL['stone_layers'],1)
if __name__=='__main__':unittest.main(verbosity=2)
