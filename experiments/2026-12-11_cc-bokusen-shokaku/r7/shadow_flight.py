"""Compare the S3 flight hypothesis against observed JP DP, then Run50 floor."""
from utility import Trial,squad,thirteen,S,OUT,r6,SEEDS,ProcessPoolExecutor

def probe(task):
    k,flight,seed=task
    if k==50:
        p=squad.inputs()
        obs=[]
    else:
        p,obs=thirteen(k)
    b=Trial(dict(p,seed=seed,model=dict(p.get('model',{}),enemy_contact='base',air_windup_f=None,recall_flight=flight)))
    b.mode='floor' if k==50 else 'deployment'
    b.fish_cost=2
    pts=[o for o in obs if o['id'].startswith(('s010','s012','s013','s015'))]
    r=b.run(330,pause=None if k==50 else 27,samples=[o['t'] for o in pts])
    frames={x['t']:x for x in b.frames}
    return dict(k=k,flight=flight,seed=seed,errors=b.errors[:1],
        dp=[(o['id'],o['dp'],frames[o['t']]['dp']) for o in pts if o['t'] in frames],
        contacts=[x for x in b.log if x['event']=='recall_hit' and x['t']<10],
        result=r['outcome'] if r is not b else 'PAUSED')

if __name__=='__main__':
    tasks=[(k,f,0) for k in S for f in (False,True)]+[(50,True,s) for s in (50002,*SEEDS)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(probe,tasks))
    r6.save(OUT/'shadow_flight_1f.json',rows,True)
    for x in rows[:12]: print(x['k'],x['flight'],[(a,b) for _,a,b in x['dp']])
    print([x['seed'] for x in rows if x['result']=='VICTORY'])
