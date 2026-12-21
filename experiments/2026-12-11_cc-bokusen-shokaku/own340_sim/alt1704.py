from own340_sim.ethan1704 import *
def alt(i):
    q=variant(tile=None)
    q['events']=sorted([dict(a,t=225.) if a['t']==219.16 else a for a in q['events']],key=lambda a:a['t'])
    c=fork34(base,q,238.6,lambda z:z.rng.seed(i))
    if c.t<238.6 or c.kills!=29 or any(k in c.enemies for k in [42,43,44]):return [i,c.t,c.kills]
    b=fork34(c,q,248.2,adjust)
    if b.t<248.2 or b.dp!=22:return [i,b.t,c.kills,b.dp]
    out=[]
    for t in (252.2,262):
        ev=sorted([dict(a,t=t) if a['t']==252.2 else a for a in q['events']],key=lambda a:a['t'])
        d=fork34(b,dict(q,events=ev),290)
        out.append(score(d))
    return [i,b.t,c.kills,b.dp,*out]
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(3) as pool:
        rows=pool.map(alt,range(108524,108608))
    (OUT/'alt1704.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    print(sum(r[1]>=238.6 and r[2]==29 for r in rows),[(r[0],r[4][:3],r[5][:3]) for r in rows if len(r)>4])
