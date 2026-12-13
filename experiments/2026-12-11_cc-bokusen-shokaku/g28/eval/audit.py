"""Independent checks on all exported scores, including failure coverage."""
from summarize import *
import unittest
from collections import Counter
from itertools import combinations
class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=book()
    def test_paired_manifest(self):
        self.assertEqual([len(rs['A']['trials']) for rs in self.b.values()],[5,11,4,10,8])
        for panel,rs in self.b.items():
            actual=ev.observations(PANELS[panel])
            for v,r in rs.items():
                self.assertEqual(r['sources'],sources(v))
                self.assertEqual(set(r['trials']),set(actual))
                for k,rows in r['rows']['battle'].items():
                    self.assertEqual({t:x for t,x,_ in rows},actual[k])
                if v!='R':
                    model='AR' if panel=='development' and v=='A' else v
                    old=ev.read(LEGACY/f'{model}_{panel}.json')
                    for key,x in r['rows'].items():self.assertEqual(x,old['rows'][key])
    def test_plan_inputs(self):
        for d in PANELS.values():
            for k in ev.observations(d):
                p=plan_for(d,k)
                self.assertNotIn('model',p)
                self.assertNotIn('observations',p)
                self.assertNotIn('result',p)
                self.assertEqual(p.get('seed',0),0)
    def test_scoring(self):
        for rs in self.b.values():
            for r in rs.values():
                for kind,data in r['rows'].items():
                    obs=[(x,y) for rows in data.values() for _,x,y in rows]
                    m=r['metrics'][kind]['all']['micro']
                    self.assertEqual(len(obs),m['n'])
                    for j,label in enumerate(('kill_mae','dp_mae','slots')):
                        self.assertEqual(m[label],round(mean(abs(x[j]-y[j]) if j<2 else int(x[j]==y[j]) for x,y in obs),5) if obs else None)
                votes=r['ranking']['battle']['votes']
                self.assertEqual(len({tuple(x['pair']) for x in votes}),len(votes))
                self.assertEqual(r['pairs']['hit'],sum(x['observed']*x['predicted']>0 for x in votes))
                self.assertEqual(r['pairs']['different'],sum(x['observed']!=0 for x in votes))
    def test_windows(self):
        for panel,rs in self.b.items():
            for v,r in rs.items():
                data=ev.read(HERE/f'{v}_{panel}_details.json')
                self.assertEqual(set(data),set(r['trials']))
                for k,d in data.items():
                    trial=r['trials'][k]
                    self.assertEqual(set(d['checks']),set(map(str,WINDOWS)))
                    for t,f in d['checks'].items():
                        self.assertLessEqual(f['as_of'],float(t)+1e-7)
                    if trial['valid']:self.assertFalse(trial['first_error'])
                    else:self.assertTrue(trial['first_error'] or trial['first_invasion'])
    def test_Q_counterexample(self):
        q=ev.read(HERE/'Q_development_details.json')
        def n(k):
            es=q[k]['checks']['119.6']['enemies']
            return sum(e[0]=='挟潮・来' and bool(e[5]) for e in es.values())
        self.assertEqual((n('D02'),n('water8')),(3,0))
        self.assertFalse(any(e['event']=='capture' and e['pos']==[6,3] and 100<=e['t']<122.05 for e in q['water8']['episodes']))
    def test_sensitivity(self):
        x=ev.read(HERE/'sensitivity.json')
        self.assertEqual(x['sources'],sources('R'))
        self.assertEqual(x['variants'].keys(),x['results'].keys())
        for panel in ['ice','development']:
            z=self.b[panel]['R']
            self.assertEqual(x['results']['default'][panel]['metrics'],z['metrics']['battle']['all']['micro'])
            for r in x['results'].values():self.assertEqual(set(r[panel]['data']),set(z['trials']))
    def test_figure(self):
        from xml.etree import ElementTree
        ElementTree.parse(HERE/'comparison.svg')
if __name__=='__main__':unittest.main()

