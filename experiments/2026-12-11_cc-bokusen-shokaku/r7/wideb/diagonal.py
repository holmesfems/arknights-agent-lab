"""Catch both second coins at (7,3) after the early portal."""
from early_fourth import *
def diagonal(tr=176.5,d=1.25,mag=201.5,shift=.3,slow=249,man=267,dr=(3,1)):
    p=catch(tr,d,mag,shift)
    times={249:slow,267:man,308.3:312}
    a=[dict(e,pos=[7,3]) if e['t']==236.4 else dict(e,pos=list(dr)) if e['t']==255 else dict(e,t=times.get(e['t'],e['t'])) for e in p['events']]
    return dict(p,events=sorted(a,key=lambda e:e['t']))
def batch(job):
    s,spec=job
    b=WaitStone(dict(diagonal(*spec),seed=s));b.interval_f=9
    if b.run(500,pause=248.09)!=b or 'マントラ' not in b.units:return []
    rows=[]
    for slow,dr in product([248.1,248.5,249,249.25,249.5,250,250.8],[(3,1),(5,0)]):
        a=b.fork(dict(diagonal(*spec,slow,267,dr),seed=s))
        if a.run(500,pause=265)!=a:continue
        for man in (265.5,267,269,272,275,276):
            pars=(*spec,slow,man,dr)
            c=a.fork(dict(diagonal(*pars),seed=s))
            rows.append((pars,result(c)))
    return rows
if __name__=='__main__':
    seeds=[463,474,468,469,479]
    prev=json.loads((HERE/'early_fourth.json').read_text())
    jobs=[]
    for s,rs in zip([463,474,478,468,469,479],prev):
        candidates=[spec for spec,(t,k,l) in rs if t==267 and spec[2]==201.5 and spec[1]==1.25]
        for spec in candidates[::max(1,len(candidates)//4)][:5]:jobs.append((s,spec))
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(batch,jobs))
    (HERE/'diagonal.json').write_text(json.dumps(list(zip(jobs,rows))),'utf8')
    for job,rs in zip(jobs,rows):print(job,max(rs,key=lambda x:x[1][0],default=None))
