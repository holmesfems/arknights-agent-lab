from study import *
import study, unittest
from plan import build
def replay(name,p,h=10):
    cutoff=55 if name.startswith('left') else (125 if name in ('right','hold') else 210)
    samples=[45.4,47,50,52] if cutoff==55 else [89.04,90.5,117,119.5,122,125]+([140,149.45,150.25,151,155] if cutoff==210 else [])
    r=study.engine.simulate(p,cutoff,samples=samples,hz=h)
    events=[e for e in r['log'] if (45.3<=e['t']<=55 and e['event'] in ('stone','kill','hit') and (e['event']!='hit' or e['source']=='ウァン'))
          or (e['t']>=110 and e['event'] in ('paralyze','aim','coin','leak','death','capture','unblock','device','retreat','burst','cancel'))]
    return dict(name=name,hz=h,valid=r['valid'],outcome=r['outcome'],errors=r['errors'][:1],leak=(r['metrics'] or {}).get('cause'),
                frames=[dict(t=f['t'],dp=f['dp'],units=list(f['units']),stones=f['stones'],hand=f['stage'].get('hand'),
                    airborne=[(i,e['pos'],e['hp']) for i,e in f['enemies'].items() if '雲中' in e['name']]) for f in r['frames']],events=events)
def evidence():
    plans={n:read(HERE/(n+'.json'))for n in ['swap','center','decoy','right','hold','left4','left5']}
    plans['wide']=read(ROOT/'g275/search/bridge_wide.json')
    plans['late']=jitter(plans['wide'],0,.2,0)
    plans['late_wall']=copy.deepcopy(plans['late'])
    for e in plans['late_wall']['events']:
        if e.get('value')=='Highland':e['t']=90.7
    plans['after']=copy.deepcopy(plans['decoy'])
    es=plans['after']['events']
    es[-2]['t']=150.85
    es.sort(key=lambda a:a['t'])
    for name in ['swap','center']:
        plans[name+'_late']=jitter(plans[name],0,.2,0)
    return {n:[replay(n,p,h) for h in ((5,10,20,30) if n in ('swap','center','decoy','wide') else (10,))] for n,p in plans.items()}
def test_rank():
    base=study.engine
    model=base.Battle(read(HERE/'center.json'),False)
    grids=model.spec['マントラ']
    return {str(x):[sorted(base.cells(g['grid'],(x,1),'right'))for g in grids]for x in [1,2]}
class Check(unittest.TestCase):
    def test_highland_failure(self):
        rows=read(HERE/'Q_evidence.json')['late'][0]
        self.assertEqual(rows['errors'][0]['reason'],'glyph unavailable')
        self.assertEqual(rows['frames'][-1]['hand'],'Highland')
        self.assertIn('彷徨の檻@6,0',rows['frames'][-1]['units'])
    def test_range(self):
        area=test_rank()
        for x,y in [(5,3),(5,0)]:
            self.assertNotIn((x,y),area['1'][1])
            self.assertIn((x,y),area['2'][1])
        for x,y in [(4,2),(4,0)]:
            self.assertNotIn((x,y),area['1'][0])
            self.assertIn((x,y),area['2'][0])
    def test_spacing(self):
        for n in ('swap','center','decoy'):
            plan=read(HERE/(n+'.json'))
            stones=[a['t'] for a in plan['events'] if a.get('value')=='Stone']
            self.assertGreaterEqual(min(b-a for a,b in zip(stones,stones[1:])),4.4)
            self.assertEqual(len(plan['loadout']),7)
    def test_late(self):
        for n in ('swap','center'):
            row=replay(n,jitter(read(HERE/(n+'.json')),0,.2,0))
            self.assertTrue(row['valid'],row['errors'])
    def test_tick(self):
        for n in ('swap','center'):
            plan=read(HERE/(n+'.json'))
            rows=[replay(n,plan,h)for h in (10,20)]
            self.assertTrue(all(r['valid'] and r['leak'] for r in rows))
            self.assertLessEqual(abs(rows[0]['leak']['t']-rows[1]['leak']['t']),5)
if __name__=='__main__':
    model=sys.argv.pop(1)
    setup(model)
    save(model+'_evidence.json',evidence())
    if model=='R':
        save('ranges.json',test_rank())
        unittest.main(verbosity=2)
