from explore920 import *
def replay(mode,seed):
    p=json.loads(Path('gate_plan.json').read_text('utf8'))
    e=p['events']
    if mode=='early':
        next(a for a in e if a.get('name')==KAL and a['op']=='skill')['t']=33.2
        e.extend([skill(118.5,KAL),dict(dev(118.7,'Anchor',4,0),facing='down')])
    if mode=='jitter':
        rng=random.Random(90000+seed)
        for a in e:
            if a['t']:a['t']=round(a['t']+rng.randint(-1,1)/30,7)
    if mode=='noKnife':p['events']=[a for a in e if a.get('value')!='Knife']
    if mode=='old':p=opening()
    return outcome(run13(p,seed))
def trial(x):return replay(*x)
if __name__=='__main__':
    results={}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for mode,n in [('old',1),('noKnife',1),('early',12),('jitter',100),('fixed',100)]:
            rows=list(pool.map(trial,[(mode,i) for i in range(3000,3000+n)],chunksize=2))
            results[mode]=rows
            print(mode,Counter(s['k'] for s in rows),sum(bool(s['errors']) for s in rows),min(s['t'] for s in rows),max(s['t'] for s in rows),next((s['errors'][0] for s in rows if s['errors']),None),flush=True)
            Path('validation920.json').write_text(json.dumps(results,ensure_ascii=False),encoding='utf8')
