"""G3P-based cancellation sensitivity, no device input or changes to observations."""
from run50_pause import run,SEEDS,ProcessPoolExecutor,F,M,product,r6
from model import Model,OUT
import statistics

FRAMES=(15,16,17,18,22,111)
def archive(task):
    name,p=task
    rows=[]
    for f in FRAMES:
        b=Model(p,measured_coins=False,enemy_cancel_f={F:f,M:f})
        r=b.run(210)
        rows.append(dict(f=f,status=r['outcome'],t=b.t,done=b.done,kills=b.kills,
                         leak=b.leaks[:1],err=b.errors[:1]))
    return name,rows

def compare(task):
    f,seed,w=task
    x=run((f,f,seed,True) if w else (f,f,seed))
    return dict(f=f,seed=seed,wind=w,**{k:x[k] for k in ('win','done','stop','leaks','errors')})

if __name__=='__main__':
    plans={p.stem:r6.read(p) for folder in (r6.HERE/'inputs',OUT/'inputs') for p in sorted(folder.glob('*.json'))}
    plans['bridge']=r6.read(r6.HERE/'plans/bridge.json')
    with ProcessPoolExecutor(max_workers=5) as pool:
        before=dict(pool.map(archive,plans.items()))
        r6.save(OUT/'pause_archive.json',before,True)
        rows=list(pool.map(compare,product(FRAMES,(50002,*SEEDS),(False,True))))
    r6.save(OUT/'pause_adoption.json',rows,True)
    for i,f in enumerate(FRAMES):
        q=[a[i] for a in before.values()]
        print(f,len(q),sum(a['status']=='INVALID' for a in q),statistics.mean(a['t'] for a in q),
              [[x['seed'] for x in rows if x['wind']==w and x['f']==f and x['win']] for w in (False,True)])
