"""Offline replication of early attack interruptions and later regression checks."""
from utility import S,Trial,SEEDS,OUT,r6,squad,thirteen,ProcessPoolExecutor,product,Counter
from battle import DATA
FLY='雲中墨賊・蝕'
def simulate(task,*,recall_chain=False):
    k,seed,margin,f=task
    p=thirteen(k)[0] if k!=50 else squad.inputs()
    plan=dict(p,seed=seed,model=dict(p.get('model',{}),enemy_contact='base',air_margin=margin,air_windup_f=f,recall_chain=recall_chain,recall_flight=False))
    b=Trial(plan)
    b.mode='floor' if k==50 else 'deployment'
    b.fish_cost=2
    r=b.run(330,pause=None if k==50 else 111)
    kills=[(x['id'],x['t']) for x in b.log if x['event']=='kill' and x['id']<len(DATA['spawns'])]
    interrupts=[(x['t'],x['left']) for x in b.log if x['event']=='cancel' and x['id']==1 and x['t']<32]
    jumps=[(x['t'],x['target']) for x in b.log if x['event']=='hit' and x['kind']=='element'
        and 27<=x['t']<28 and x['source']=='マントラ']
    return dict(k=k,seed=seed,margin=margin,f=f,kills=kills[2:13],cancel=interrupts,jumps=jumps,
                outcome='PAUSED' if r is b else r['outcome'],stop=b.t,leak=b.leaks[:1])
if __name__=='__main__':
    tasks=[(k,s,m,f) for k in (17,27,50) for s in (50002,*SEEDS)
           for m,f in ((0,9),(.02,9),(.02,39),(.25,39))]
    with ProcessPoolExecutor(max_workers=5) as pool: rows=list(pool.map(simulate,tasks))
    r6.save(OUT/'air_probe.json',rows,True)
    print(Counter((r['margin'],r['f'],r['outcome']) for r in rows if r['k']==50))
