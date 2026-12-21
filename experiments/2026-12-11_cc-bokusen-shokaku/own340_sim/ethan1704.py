from own340_sim.pairs1704 import *
def later(i):
    start=anchor_short(i)
    rows=[]
    for t in (220.5,222.5,225,229.4):
        q=variant(tile=None)
        q['events']=sorted([dict(a,t=t) if a['t']==219.16 else a for a in q['events']],key=lambda a:a['t'])
        c=fork34(start,q,238.6)
        if c.t<238.6 or c.kills!=29 or any(k in c.enemies for k in [42,43,44]):continue
        d=fork34(c,q,290,adjust)
        if not any(x['event']=='retreat' and x['name']=='テキサス' and x['t']>248 for x in d.log):continue
        rows.append([i,t,score(d)])
    return rows
def anchor_short(i):
    return fork34(base,p,219,lambda z:z.rng.seed(i))
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(3) as pool:
        rows=sum(pool.map(later,seeds),[])
    (OUT/'ethan1704.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    print([(i,t,s[:3]) for i,t,s in rows])
