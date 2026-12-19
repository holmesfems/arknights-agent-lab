"""Try to delay the third coin carrier before crossing the lower portal.
Include both parties of riders. Test the reachable lower tiles only.
"""
from block47 import *
def cover48(*,exit=188.8,k=241.64,s=262.2,mm=254.95,c6=263.4,dest=(7,4),eb=272.97,**kw):
    p=make45(2,exit=exit,k=k,s=s,m=mm,c6=c6,dest=dest,**kw)
    p['events']=[a for a in p['events'] if a['t']<270]+[skill(eb,E,2)]
    return p
def trial48(job):
    seed,exit,k=job
    rows=[]
    p=cover48(exit=exit,k=k)
    a=sim16(p,seed,253,Corner27)
    if a.errors or a.leaks:return []
    for ms in (253.36,254.95,256.48):
        for s in [255.4,262.2]:
            u=dict(k=k,exit=exit,s=s,mm=ms)
            b=fork34(a,cover48(**u),260)
            if b.errors or b.leaks:continue
            for t,xy in [(262.43,(7,4)),(263.37,(7,4)),(262.78,(8,5)),(261.21,(7,5)),(263.61,(7,2)),(266.14,(7,2))]:
                v=dict(u,c6=t,dest=xy)
                c=fork34(b,cover48(**v),273)
                if c.errors or c.leaks:continue
                d=fork34(c,cover48(**v),305)
                r=stat36(d,(seed,v))
                r['cat6']=[l['targets']for l in d.log if l['event']=='trigger_cat'and l['t']>=260]
                rows.append(r)
    return rows
def rank48(d):return d['t']>296,len(d['dead'])<=1,d['t'],d['k']
if __name__=='__main__':
    jobs=[(*v,k)for v in seeds46()for k in (236.48,238.54,241.64,243.72,246.02)]
    random.Random(48).shuffle(jobs);rows=[]
    with ProcessPoolExecutor(6)as ex:
        for group in ex.map(trial48,jobs):
            rows+=group
            if group:save('v8_cover48',rows)
    print(len(rows),Counter(int(d['t'])for d in rows))
    if rows:print(max(rows,key=rank48))
