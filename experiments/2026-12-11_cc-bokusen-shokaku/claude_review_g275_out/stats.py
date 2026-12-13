"""Independent recomputation of HUD MAE from g275/eval/<M>_<split>.json rows,
with trial-level bootstrap CIs, late-window (t>=100) MAE, and a censoring check.
Usage: stats.py EVAL_DIR OUT.json"""
import json, sys, random, math
from pathlib import Path
E=Path(sys.argv[1]); out={}
def mae(rows,i): return sum(abs(o[i]-p[i]) for _,o,p in rows)/len(rows) if rows else None
def boot(by,i,B=4000,seed=1):
    rng=random.Random(seed); keys=list(by); vals=[]
    for _ in range(B):
        s=[r for k in (rng.choice(keys) for _ in keys) for r in by[k]]
        vals.append(mae(s,i))
    vals.sort(); return [round(vals[int(.025*B)],3),round(vals[int(.975*B)],3)]
for f in sorted(E.glob('*_*.json')):
    m,split=f.stem.split('_',1)
    if m not in ('A','C','Q','B','F','P') or split not in ('development','holdout','validation','secondary','ice'): continue
    d=json.loads(f.read_text(encoding='utf8')); rows=d.get('rows',{}).get('battle',{})
    if not rows: continue
    allr=[r for v in rows.values() for r in v]
    late={k:[r for r in v if r[0]>=100] for k,v in rows.items()}
    ends={k:d['trials'][k].get('end') for k in rows}
    obs_last={k:max(r[0] for r in v) for k,v in rows.items() if v}
    out[f.stem]=dict(trials=len(rows),points=len(allr),valid=sum(t.get('valid',False) for t in d['trials'].values()),
        kill=round(mae(allr,0),3),dp=round(mae(allr,1),3),slots=round(sum(o[2]==p[2] for _,o,p in allr)/len(allr),3),
        kill_ci=boot(rows,0),late_points=sum(map(len,late.values())),
        late_kill=round(mae([r for v in late.values() for r in v],0),3) if any(late.values()) else None,
        zero_err_share=round(sum(o[0]==p[0]==0 for _,o,p in allr)/len(allr),3),
        truncated=[k for k in rows if ends[k] and obs_last.get(k,0)<ends[k]-1e-6 and not d['trials'][k].get('valid')])
for k,v in out.items(): print(k,v)
Path(sys.argv[2]).write_text(json.dumps(out,indent=1),encoding='utf8')
# pair test
from math import comb
def binom_ge(k,n): return sum(comb(n,j) for j in range(k,n+1))/2**n
def wilson(k,n,z=1.96):
    p=k/n; c=(p+z*z/(2*n))/(1+z*z/n); h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n); return round(c-h,3),round(c+h,3)
print('pairs 17/27 one-sided p=',round(binom_ge(17,27),3),'wilson',wilson(17,27))
