"""Joint DP and target sweep for the second half of the opener."""
from aligned12 import *

def work(job):
    i3,i4,cat,m,asc,se=job
    p=flag_stage(cat2=77.29,it3=i3,it4=i4,cat3=cat,m2=m,a2=asc,
                 retire=min(i4+11.93,122.6),bagout=134.8,flag=134.94)
    b=sim12(p,seed=se,end=161)
    dps={e['action']['t']:e['before']['dp']for e in b.actions}
    live=[i for i in [20,21,23] if i in b.enemies]
    n=sum(e['event']=='kill'and e['t']<141 and e['id']<57 for e in b.log)
    return dict(seq=job,t=round(b.t,2),k=b.kills,pre141=n,live=live,dp=dps.get(97.67),
                bag=dps.get(123.3),dead=[e['name']for e in b.deaths],
                fail=b.errors[0]['reason'] if b.errors else None,leak=[e['id']for e in b.leaks])
if __name__=='__main__':
    jobs=[(i3,i4,c,m,m+.62,0)
        for i3,i4 in [(75.97,108.39),(76.23,108.61),(76.52,108.88)]
        for c in [123.45,124.1,124.62,124.91,125.12,126.13,127.56,127.97]
        for m in [127.95,128.56,128.85,129.34,129.99,130.6,131.24,132.35,133.39]]
    with ProcessPoolExecutor(5)as pool:
        rows=list(pool.map(work,jobs,chunksize=2))
    save('v8_sweep14',rows)
    print(Counter((r['fail'],r['k']) for r in rows))
    print('bird deaths',Counter(3-len(r['live']) for r in rows if r['t']>=141))
    for v in sorted(rows,key=lambda q:(q['t']>=160, -len(q['live']),q['pre141'],q['k'],-len(q['dead'])),reverse=True)[:4]:print(v)
