"""Sensitivity to skill phases and hit zones. Development data only."""
import sys
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
sys.path.append(str(Path(__file__).resolve().parents[1]))
from g25_study import *

def trial(job):
    label,spec=job
    c=observations(DEV)[label]
    r=run(load(label),spec,180,True,c)
    f={x['t']:x for x in r['frames']}
    return dict(total=sum(abs(f[t]['kills']-x[0]) for t,x in c.items()),
                early=sum(abs(f[t]['kills']-x[0]) for t,x in c.items() if t<110),
                late=sum(abs(f[t]['kills']-x[0]) for t,x in c.items() if t>=140),
                slots=sum(f[t]['slots']!=x[2] for t,x in c.items() if t>=140),
                inv=r['metrics']['defense'],issues=[e['t'] for e in r['errors']],
                kills=[(e['t'],e['id']) for e in r['log'] if e['event']=='kill' and e['id']<57])

def compare(specs,name,labels=("D02","A04","seven23")):
    specs=list(specs)
    with ProcessPoolExecutor(6) as pool:
        results=iter(pool.map(trial,((k,s) for s in specs for k in labels)))
        out=[dict(model=s,rows={k:next(results) for k in labels}) for s in specs]
    import json
    Path(__file__).with_name(name+'.json').write_text(json.dumps(out,ensure_ascii=False),encoding='utf8')
    def cost(d):
        return sum(v['total'] for v in d['rows'].values())
    for d in sorted(out,key=cost)[:5]:
        print(d['model'],[(v['total'],v['early'],v['late'],v['slots']) for v in d['rows'].values()])

if __name__=='__main__':
    compare((dict(mag_phase=p,mag_reset=r,mag_center=c,mag_retro=a) for p,r,c,a in
             product((0,.5,1,1.5,2,2.5,3),(False,True),(False,True),(False,True))),"mag")

