"""Check initial DP gauge phase on real 7-slot traces without editing DP or actions."""
from history import seven,Model,json,HERE,ProcessPoolExecutor
def run(job):
    k,phase=job
    p,obs=seven(k)
    b=Model(dict(p,seed=0,phase=phase))
    last={r['t']:r for r in obs if r.get('dp') is not None}
    r=b.run(obs[-1]['t'],samples=sorted(last))
    delta=[(a['t'],a['dp']-last[a['t']]['dp']) for a in b.frames if a['t'] in last and a['t']<b.t and a['t']<=140.12]
    return dict(run=k,phase=phase,end=b.t,kills=b.kills,reason=b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else r['outcome'],n=len(delta),error=sum(abs(d) for _,d in delta),diff=[x for x in delta if x[1]])
if __name__=='__main__':
    jobs=[(k,phase) for k in (14,15,16,18,19,20,53,54,55,56) for phase in (0,5,10,20,30,40,50,60,80,100,150,200)]
    with ProcessPoolExecutor(9) as pool:
        rows=list(pool.map(run,jobs))
    (HERE/'phase_history.json').write_text(json.dumps(rows,indent=2),'utf8')
    for r in rows:
        if r['run']==18:print(r['phase'],r['end'],r['kills'],r['reason'],r['error'],r['n'])
