from next920 import *
def vary(key):
    t,it=key
    p=json.loads(Path('gate_plan.json').read_text('utf8'))
    for a in p['events']:
        if a.get('name')==E:
            a['t']=t if a['op']=='deploy' else max(113.1,t+21.2)
        if a.get('name')==INES and a['t']>110:
            a['t']=it+(0 if a['op']=='deploy' else .15)
    p['events'].sort(key=lambda a:a['t'])
    return p
def evaluate(x):
    key,i=x
    b=run13(vary(key),i)
    return dict(outcome(b),fish=[l['t'] for l in b.log if l['event']=='ethan_bind' and l['id']==19])
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=6) as pool:
        keys=list(itertools.product([89.3,89.8,90.3,90.8,91.3,91.8,92.3],[112.2,113.4,114.4]))
        rows=stage(pool,keys,range(44,48),evaluate,'phase_screen')
        winner=rows[0]['key']
        stage(pool,[winner],range(4000,4100),evaluate,'phase_holdout')
        Path('phase_plan.json').write_text(json.dumps(vary(winner),ensure_ascii=False,indent=2),encoding='utf8')
