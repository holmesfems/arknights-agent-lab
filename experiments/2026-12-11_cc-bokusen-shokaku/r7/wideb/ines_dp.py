"""Compare Ines S2 DP timing hypotheses with archived seven-operator actions."""
from history import seven,Model,json,HERE,ProcessPoolExecutor
from collections import Counter
def check(job):
    k,mode,*frame=job
    p,obs=seven(k)
    b=Model(dict(p,seed=0,model=dict(p.get('model',{}),ines_s2_dp=mode,ines_s2_windup_f=frame[0] if frame else None)))
    last={r['t']:r for r in obs if r.get('dp') is not None}
    r=b.run(obs[-1]['t'],samples=sorted(last))
    delta=[(a['t'],a['dp']-last[a['t']]['dp']) for a in b.frames if a['t'] in last and a['t']<b.t]
    return dict(run=k,mode=mode,end=b.t,kills=b.kills,reason=b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else r['outcome'],n=len(delta),error=sum(abs(d) for _,d in delta),delta=delta)
if __name__=='__main__':
    jobs=[(k,mode) for k in (14,15,16,18,19,20,35,53,54,55,56) for mode in ('start','launch','impact')]
    with ProcessPoolExecutor(9) as pool:
        rows=list(pool.map(check,jobs))
    (HERE/'ines_dp.json').write_text(json.dumps(rows,indent=2),'utf8')
    for i in range(0,len(rows),3):
        group=rows[i:i+3]
        n=min(x['n'] for x in group)
        print(group[0]['run'],n,[(round(x['end'],2),x['reason'],sum(abs(d) for t,d in x['delta'][:n])) for x in group])
