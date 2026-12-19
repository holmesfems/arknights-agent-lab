"""Screen opening variations before varying the actions after 188 s."""
from path16 import *
def plan17(*,ip=189.04,stop=188.76,ac=194.7,bagpos=(6,0),m=128.85,a=129.44,
           bagcast=129.12,kt=106.04,bind=160.62,stun=156.65,cat=124.1,cat4=170.93,
           catpos=(7,3),kt3=170.46,**kw):
    p=five(kt2=kt,m2=m,a2=a,cat3=cat,bagcast=bagcast,cat4=cat4,catpos=catpos,kt3=kt3,
           shutdown=stop,bind=bind,stun=stun,asc3=ac,**kw)
    if ip:p['events']+=[dep(ip,INES,3,0),skill(ip+.14,INES,2)]
    for v in p['events']:
        if v.get('name')==BAG and v['op']=='deploy' and v['t']>100:v['pos']=list(bagpos)
    p['events'].sort(key=lambda v:v['t'])
    return p
def key17(k):
    pos,kt,c,m,bs,delay=k
    return dict(bagpos=pos,kt=kt,kt3=max(kt+64.9,170.1),cat=c,m=m,bagcast=bs,a=m+delay)
def score17(k,s=0,end=233,model=Jump):
    p=plan17(**key17(k))
    b=sim16(p,s,end,model)
    ids={l['id']:round(l['t'],2)for l in b.log if l['event']=='kill'and l['id']<57}
    dead={l['name']:round(l['t'],2) for l in b.deaths}
    return dict(seq=k,s=s,t=round(b.t,2),k=b.kills,dp=b.dp,
        dead=dead,err=b.errors[:1],leak=b.leaks[:1],at140=sum(t<140 for t in ids.values()),
        birds=sum(i in ids for i in (20,21,23)),fish=[i for i in ids if i in (18,19,26,30,34)])
def rank17(r):
    return (not r['err'],sum(r['dead'].get(n,300)>195 for n in (KAL,E,ASC,TRAG)),r['t'],r['k'],len(r['fish']))
if __name__=='__main__':
    jobs=list(product([(6,0),(7,0)],[104.79,105.48,106.04],[123.55,124.1,124.87],
                     [127.95,128.85,129.65,130.37,131.24],[127.7,129.13,130.74],[.67,2.1]))
    random.Random(496).shuffle(jobs)
    with ProcessPoolExecutor(5)as ex:
        rows=[]
        for n,r in enumerate(ex.map(score17,jobs,chunksize=2)):
            rows.append(r)
            if n%100==99:save('v8_search17',rows)
    save('v8_search17',rows)
    print(len(rows),Counter(l['birds']for l in rows),Counter(l['err'][0]['reason']if l['err']else '-'for l in rows))
    print(*sorted(rows,key=rank17,reverse=True)[:2],sep='\n')
