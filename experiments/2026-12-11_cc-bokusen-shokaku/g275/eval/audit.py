"""Audit the held-out replay, including overlaps, raw score checks, and candidate retention."""
import unittest
from panel import manifest, read, LOCK, HERE
from score import PANELS,ev
from compare import rank

class Audit(unittest.TestCase):
    def test_manifest(self):
        self.assertEqual(manifest(),read(LOCK))
        self.assertEqual(len(read(HERE/'reserved.json')['include']),69)
        self.assertEqual(sum(e['eligible'] for e in read(HERE/'exclusions.json').values()),46)

    def test_ice(self):
        d=PANELS['ice']
        seen=[]
        for split in PANELS.values():
            for label,x in read(split/'observed.json').items():
                if split==d:
                    self.assertNotIn(x['observations'],seen)
                    p=read(d/(label+'.json'))
                    self.assertEqual(set(p),{'contract','events','loadout'})
                    for a in p['events']:
                        self.assertLessEqual(set(a),{'op','t','name','cost','pos','value','slot','facing'})
                    self.assertEqual(read(d/'audit.json')[label[4:20]+'/'+label[21:]+'.json'],'included')
                seen.append(x['observations'])
        self.assertEqual(len(read(d/'observed.json')),8)

    def test_old_replay(self):
        for panel in ['development','validation','secondary']:
            a=read(HERE/('A_'+panel+'.json'))
            old=read(HERE.parents[1]/'g25_next/results'/(panel+'_new.json'))
            for key in ['valid','metrics','ranking','video','rows']:
                self.assertEqual(a[key],old[key])

    def test_comparable(self):
        for panel,d in PANELS.items():
            actual=ev.observations(d)
            for m in 'ABC':
                r=read(HERE/(m+'_'+panel+'.json'))
                self.assertEqual(set(actual),set(r['trials']))
                assert r['engine']==m
                for k,rows in r['rows']['battle'].items():
                    self.assertEqual({t:v for t,v,p in rows},actual[k])
                self.assertEqual(ev.aggregate(r['rows']['battle']),r['metrics']['battle'])
                self.assertEqual(ev.pairs(r['rows']['battle']),r['ranking']['battle'])
                self.assertEqual(sum(len(c) for c in actual.values()),r['metrics']['battle']['all']['micro']['n'])

    def test_ties(self):
        rows={k:[[140,[x],[y]]] for k,x,y in [('a',1,5),('b',2,5),('c',3,5)]}
        r=rank(rows,{'a','b'},140)
        self.assertIsNone(r['rho'])
        self.assertAlmostEqual(r['retained'],1/3,places=5)
        self.assertEqual(r['retained_valid'],0)
        self.assertEqual(ev.pairs(rows)['mean'],0)

if __name__=='__main__':
    unittest.main()
