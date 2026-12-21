from own340_sim.pairs1704 import *
def tune(i):
    def q(asc,tile):
        a=variant(asc=asc,tile=tile)
        a['events']=[e for e in a['events'] if e['t']!=285.6]
        a['events']=sorted([dict(e,t=225.) if e['t']==219.16 else e for e in a['events']],key=lambda e:e['t'])
        return a
    a=q(262,None)
    c=fork34(base,a,238.6,lambda z:z.rng.seed(i))
    b=fork34(c,a,248.2,adjust)
    d=fork34(b,a,255.5)
    rows=[]
    for asc,tile in [(t/10,None) for t in range(2560,2641,5)]+[(255.9,None),(258.6,None)]:
        v=q(asc,tile)
        f=d
        if tile:f=fork34(d,v,258.5)
        g=fork34(f,v,290,(lambda z:setattr(z,'dp',-3)) if tile else None)
        rows.append([i,asc,tile,f.dp,score(g),g.leaks,[(x['t'],x['event'],x.get('name'),x.get('sp')) for x in g.log if x['t']>=250 and x['event'] in ('skill','wait')]])
    return rows
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(3) as pool:
        rows=sum(pool.map(tune,[108530,108550,108553,108565]),[])
    (OUT/'grid1704.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    print([(r[0],r[1],r[2],r[3],r[4][:3]) for r in rows if r[4][0]>=285.6])
