"""JP 32/33/34. Compare timing of Ethan and Kal'tsit, reusing identical
prefixes up to t160 in each seed. Tune knife from the cost at t212.20."""
from joint42 import *
def p43(variant=33,*,et=161.86,kl=169.39,knife=212.23,ct=None,**kw):
    if variant==34:
        r=joint42(33,**dict(dict(bp=105.48,c4=172.09),**kw))
    else:r=joint42(variant,**kw)
    for v in r['events']:
        t=v['t']
        if v.get('name')==E and v['op']=='skill':
            v['t']=et if t<190 else et+55.52*round((t-162)/55)
        if 168<t<171 and v.get('name')==KAL:v['t']=kl
        if 211<t<213 and v.get('value')=='Knife':v['t']=knife
        if ct and v.get('value')=='Cat'and 215<t<218:v['t']=ct
    r['events'].sort(key=lambda q:q['t'])
    return r
def replay43(job):
    variant,seed=job
    base=sim16(p43(variant),seed,160,Corner27)
    if base.errors or base.leaks:return [stat36(base,(variant,seed,0,0))]
    rows=[]
    for et in (161.86,163.95,166.18):
        for kl in ([170.77] if variant==34 else [169.39,170.74]):
            p=p43(variant,et=et,kl=kl)
            b=fork34(base,p,298)
            r=stat36(b,(variant,seed,et,kl))
            r['cost']=[(round(z['action']['t'],2),z['before']['dp'])for z in b.actions if 207<z['action']['t']<245]
            rows.append(r)
    return rows
def brief43(r):
    for v in sorted(set((q['v'][0],*q['v'][2:]) for q in r)):
        z=[q for q in r if (q['v'][0],*q['v'][2:])==v]
        print(v,len(z),sum(q['t']>=211 for q in z),sum(q['t']>=247 for q in z),sum(q['t']>=290 and len(q['dead'])<=1 for q in z))
    print(Counter((int(q['t']//10),q['err'][0]['reason']if q['err']else '-')for q in r))
if __name__=='__main__':
    rows=[]
    jobs=list(product([32,33,34],range(32)))
    random.Random(43).shuffle(jobs)
    with ProcessPoolExecutor(6)as pool:
        for group in pool.map(replay43,jobs):
            rows+=group
            if len(rows)%15<4:save('v8_timing43',rows)
    save('v8_timing43',rows);brief43(rows)
