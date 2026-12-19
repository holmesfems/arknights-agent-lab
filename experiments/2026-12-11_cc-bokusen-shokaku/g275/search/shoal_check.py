from stress import shift
import shoal,json,statistics
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
d=Path(__file__).resolve().parent
def run(args):
    seed,air,exit_mode=args
    plan=shoal.load(str(d/'bridge_wide.json'))
    if seed:plan=shift(plan,seed)
    plan.update(seed=seed-2000 if seed else 0,model={'paired_slow':air},stage={'fortune_exit':exit_mode})
    r=shoal.simulate(plan,210)
    return dict(jitter=seed,model='F' if exit_mode else 'Q',air=air,valid=r['valid'],outcome=r['outcome'],
                error=r['errors'][:1],leak=(r.get('metrics') or {}).get('cause'),rescues=sum(x['rule']=='F' for x in r['choices']))
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        rows=list(pool.map(run,[(i,a,f) for i in [0,*range(5050,5114)] for a in [.075,1] for f in [False,True]],chunksize=4))
    for a in [.075,1]:
        for v in ['Q','F']:
            s=[r for r in rows if r['model']==v and r['air']==a and r['jitter'] and r['valid']]
            print(a,v,len(s),statistics.median(r['leak']['t'] for r in s),sum(r['outcome']=='VICTORY' for r in s))
    (d/'shoal_check.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
