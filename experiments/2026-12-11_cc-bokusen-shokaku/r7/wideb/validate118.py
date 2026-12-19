"""Conditional R7 only, no modification to g28 defaults."""
from narrow118 import *
def make():
    d=tail(narrow(replay(3315)),243.8,254,262.7)
    return edit(d,{287.2:(284.2,(3,3)),294.3:(293,None)}).plan
def check(job):
    s,t,delta=job
    p=json.loads((HERE/'candidate118.json').read_text('utf8'))
    for e in p['events']:
        if e['t']==t:e['t']=round(t+delta,7)
    p['events'].sort(key=lambda x:x['t'])
    return [s,t,delta]+report(replay(s,p))
if __name__=='__main__':
    p=make()
    (HERE/'candidate118.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),'utf8')
    for s in (3315,3394):print(check((s,None,0)),flush=True)
    with ProcessPoolExecutor(4) as pool:
        for name,jobs in [('holdout',[(s,None,0) for s in range(4000,4096)]),('timing',[(s,t,d) for s in (3315,3394) for t in (165.5,173.69,190,196.3,226.48,230.55,239.2,243.8,254,280,284.2,293) for d in (-.1,.1)])]:
            rows=list(pool.map(check,jobs))
            (HERE/(name+'118.json')).write_text(json.dumps(rows,ensure_ascii=False),'utf8')
            print(name,Counter(x[5] for x in rows),Counter(x[1] for x in rows if x[5]=='VICTORY'),flush=True)
