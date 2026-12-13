"""[para-stop variant: PARA_POST env, default 3.7 s, all enemies; until 330 s]
Independent robustness study of g275/search/bridge_wide.json under Q (shoal).
Fresh seeds (timing 9100+, battle 7100+), independent per-action uniform jitter,
constant lateness bias, tick rate, and air-slow hypothesis.  Usage: wide_stress.py ROOT"""
import sys, json, random, statistics, copy
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
def setup(root):
    sys.path[:0]=[str(root/'g275'),str(root)]
    import shoal, os
    sys.path.insert(0,str(Path(__file__).resolve().parent)); import parastop_patch
    post=float(os.environ.get('PARA_POST','3.7'))
    if post: parastop_patch.patch(post)
    return shoal
def jit(plan,r,bias,seed):
    p=copy.deepcopy(plan); rng=random.Random(seed)
    # Group shift: actions sharing an original time move together; order preserved
    # (a human performs them in sequence). Same convention as g275/search/stress.shift.
    delta={}; t=0
    for a in p['events']:
        o=a['t']
        if o not in delta: delta[o]=bias+(rng.uniform(-r,r) if r else 0)
        t=max(t,round(o+delta[o],3)); a['t']=t
    return p
def run(args):
    root,cond,i=args; shoal=setup(Path(root))
    plan=shoal.load(str(Path(root)/'g275/search/bridge_wide.json'))
    r,bias,hz,air,bseed=cond['r'],cond['bias'],cond['hz'],cond['air'],7100+i
    p=jit(plan,r,bias,9100+i); p.update(seed=bseed,model={'paired_slow':air})
    res=shoal.simulate(p,330,hz=hz)
    m=res.get('metrics') or {}
    return dict(cond=cond['name'],i=i,valid=res['valid'],outcome=res['outcome'],err=(res['errors'][:1] or [{}])[0].get('reason'),
                err_t=(res['errors'][:1] or [{}])[0].get('t'),leak=(m.get('cause') or {}).get('t') if isinstance(m.get('cause'),dict) else None,
                kills=m.get('kills'),defense=m.get('defense'),stops=__import__('parastop_patch').HITS['n'])
CONDS=[dict(name=n,r=r,bias=b,hz=h,air=a) for n,r,b,h,a in [
 ('nominal',0,0,10,.075),('pm0.1',.1,0,10,.075),('pm0.2',.2,0,10,.075),('late+0.2',0,.2,10,.075),('hz20',0,0,20,.075)]]
_OLD=[dict(name=n,r=r,bias=b,hz=h,air=a) for n,r,b,h,a in [
 ('nominal',0,0,10,.075),('pm0.1',.1,0,10,.075),('pm0.2',.2,0,10,.075),('pm0.5',.5,0,10,.075),
 ('late+0.1',0,.1,10,.075),('late+0.2',0,.2,10,.075),('late+0.5',0,.5,10,.075),('early-0.1',0,-.1,10,.075),('pm0.1_air1',.1,0,10,1),
 ('hz5',0,0,5,.075),('hz20',0,0,20,.075),('hz30',0,0,30,.075),('hz60',0,0,60,.075)]]
if __name__=='__main__':
    jobs=[(str(ROOT),c,i) for c in CONDS for i in range(64 if (c['r'] or c['name']=='nominal') else 16)]
    with ProcessPoolExecutor(8) as ex: rows=list(ex.map(run,jobs,chunksize=4))
    summ={}
    for c in CONDS:
        s=[r for r in rows if r['cond']==c['name']]; v=[r for r in s if r['valid']]
        errs={}
        for r in s:
            if not r['valid']: errs[r['err']]=errs.get(r['err'],0)+1
        summ[c['name']]=dict(n=len(s),valid=len(v),wins=sum(r['outcome']=='VICTORY' for r in s),
            defense_med=statistics.median([r['defense'] for r in v if r['defense']]) if v else None,
            kills_med=statistics.median([r['kills'] for r in v if r['kills'] is not None]) if v else None,errors=errs)
        print(c['name'],summ[c['name']],flush=True)
    Path(sys.argv[2]).write_text(json.dumps(dict(summary=summ,rows=rows),ensure_ascii=False,indent=1),encoding='utf8')
