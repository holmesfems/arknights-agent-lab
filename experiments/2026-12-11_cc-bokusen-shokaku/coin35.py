"""Two simultaneous waves of coins. Try blocking both with the same center
and move Closure so the second volley also has her in range. Assess ordering."""
from branch34 import *
def center35(p,origin=(8,1),face='left',destination=(7,2),gap=0,enter=186.17,retreat=188.69):
    p=deepcopy(p)
    for v in p['events']:
        if 181<v['t']<194:
            if v.get('name')==ASH:v.update(t=enter)
            if v.get('name')==CLOSURE:
                if v['op']=='deploy':v.update(t=enter,pos=origin,facing=face)
                if v['op']=='retreat':v.update(t=retreat)
                if v['op']=='skill':v.update(t=enter+gap+.11)
            if v.get('value')=='Center':v.update(pos=destination,t=enter+gap)
            if v.get('name')==INES:v.update(t=retreat+(.11 if v['op']=='skill' else 0))
    p['events'].sort(key=lambda x:x['t'])
    return p
def sweep35(job):
    enter,seed=job
    p=p32(v34,**variants[2])
    b=sim16(p,seed,184,Corner27)
    if b.t<184:return []
    rows=[]
    for xy in ((6,2),(8,1),(8,2),(8,3),(9,1),(5,1)):
        for dst in ((7,1),(7,2),(7,3),(9,3),(6,0),(7,0)):
            for gap in (0,1/30):
                for ret in [188.45,188.73,189.0,189.3,189.64]:
                    face='left' if xy[0]>7 else 'right'
                    q=center35(p,xy,face,dst,gap,enter,ret)
                    a=fork34(b,q,191)
                    if a.errors:break
                    coins=[(round(l['t'],3),l['id'],l['target']) for l in a.log if l['t']>185 and l['event']=='coin' and l['id'] in(40,41)]
                    if len(coins)<4 or any(c==ASC for t,i,c in coins):continue
                    rows.append(dict(enter=enter,origin=xy,dest=dst,gap=gap,ret=ret,coins=coins,dp=a.dp,k=a.kills,dead=a.deaths))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(5)as pool:
        out=[r for q in pool.map(sweep35,[(t,5)for t in (185.08,185.55,185.87,186.03,186.17,186.32,186.59)])for r in q]
    save('v8_grid35',out)
    print(len(out),Counter((q['origin'],q['dest'])for q in out))
    if out:print(out[0])
