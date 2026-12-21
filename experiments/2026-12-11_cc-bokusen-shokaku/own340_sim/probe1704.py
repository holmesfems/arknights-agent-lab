from own340_sim.replay340 import *
from v2_sim import fork34
def plan():
    p=aligned_plan()
    ev=[]
    for a in p['events']:
        t=a['t']
        if t==204.59:
            a=dict(a,pos=[9,3])
            ev.append(a)
        if t==229.05: ev.append(dict(a,t=223.71,pos=[1,1]))
        if t==251.9: a=dict(a,pos=[4,1])
        if t==262 and a['name']=='トラゴーディア': t=252.2
        ev.append(dict(a,t={204.59:210,229.16:219.16,229.05:228.16,238.2:238.5,246.5:246.42 if a['op']=='retreat' else 246.7,247.5:247.99,248.3:248.2,251.9:251.8}.get(t,t)))
    p['events']=sorted(ev,key=lambda a:a['t'])
    return p
p=plan()
def anchor(seed):
    c=fork34(base,p,238.6,lambda z:z.rng.seed(seed))
    return c
def adjust(z):
    z.dp=16
    z.stock_sp.add("テキサス")
def variant(trag=252.2,ret=248.2,tile=(8,3),stone=258.6,asc=262,mantra=261.8):
    ev=[]
    for a in p['events']:
        t=a['t']
        if t==258.6:
            if not tile:continue
            a=dict(a,pos=list(tile))
        ev.append(dict(a,t={252.2:trag,248.2:ret,258.6:stone,262:asc,261.8:mantra}.get(t,t)))
    return dict(p,events=sorted(ev,key=lambda a:a['t']))
base=sim16(p,108602,200,Passed29)
def screen(i):
    c=anchor(i)
    if c.kills!=29 or c.t<238.6:return [i,c.t,c.kills]
    d=fork34(c,p,248.2,adjust)
    return [i,d.t,c.kills,[(x['t'],x['name']) for x in d.log if x['event']=='death' and x['t']>238],d.dp,round(c.enemies[60]['pos'][1],2)]
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(3) as pool:
        rows=list(pool.imap(screen, range(108524,108608)))
    (OUT/'screen1704.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    print([r for r in rows if r[1]>=248.2][:20])
