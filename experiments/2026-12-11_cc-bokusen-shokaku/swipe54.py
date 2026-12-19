"""Reload deployment order from JP after identifying Ethan's left swipe.
Separate pre-coin DP, cover from coins and danger at the upper exit."""
from face53 import *
styles54=[
# tx deployment, stun, withdraw, tile, allowed closure, exit, cat, second Mantra, exit Mantra
(144.87,149.66,150.93,(3,0),185.39,188.66,171.58,133.17,139.46),
(147.91,150.40,151.64,(6,0),185.85,188.76,172.04,132.58,140.96),
(147.91,150.40,151.64,(3,0),185.85,188.76,172.04,132.58,140.96),
(148.78,151.20,152.46,(3,0),186.,188.8,171.68,133.17,139.46),
(146.06,149.4,150.66,(6,0),185.36,188.68,172.04,132.58,140.96),
]
def jp54(style=0,*,face='left',ttile=None,t4=None,eta=None,ea=None,mexit=None,kt=104.7,kt3=169.9,ac=190.34,enter=None,leave=None,neo=None,one=None,two=None,knife=None,txpre=None,txcast=None,txoff=None,**kw):
    tx,tt,off,pos,ex,exit,c4,mt,me=styles54[style]
    mt=neo or mt
    me=mexit or me
    et=eta or (161.83 if me<140 else 162.13)
    prep=dict(best48,exit=leave or exit,k=241.64)
    p=ref52(pre=prep,eb=et+111.04,mt=mt,an=mt+1.64,tx=txpre or tx,tt=txcast or tt,off=txoff or off,ex=enter or ex,c4=t4 or c4,kt=kt,kl=kt3,et=et,asc3=ac,**kw)
    for a in p['events']:
        if a.get('name')==MANTRA and a['op']=='retreat'and 138<a['t']<143:a['t']=me
        if a.get('name')==E and a['op']=='deploy':a['t']=ea or max(me+.01,140.58)
        if a.get('value')=='Cat':
            if one and a['t']<50:a['t']=one
            if two and 74<a['t']<85:a['t']=two
        if a.get('value')=='Knife'and 165<a['t']<171:a['t']=knife or 167.83
    p['events'].sort(key=lambda v:v['t'])
    return orient53(p,face,ttile=ttile or pos)
def test54(seed):
    p=jp54()
    a=sim16(p,seed,132,Corner27)
    if not alive51(a):return [stats53(a,('initial',seed))]
    rows=[]
    for j in range(len(styles54)):
        b=fork34(a,jp54(j),160)
        if not alive51(b):rows.append(stats53(b,(str(j),seed)));continue
        for d in (0,1.87,3.42):
            et=(161.83 if styles54[j][-1]<140 else 162.13)+d
            opt=dict(style=j,eta=et)
            q=jp54(**opt)
            c=fork34(b,q,185)
            if not alive51(c):
                rows.append(stats53(c,(str(j)+'/'+str(d),seed)));continue
            z=fork34(c,q,264)
            r=stats53(z,(str(j)+'/'+str(d),seed))
            r['dp185']=c.dp
            r['dpc']=[(round(l['action']['t'],2),l['before']['dp'])for l in z.actions if 184.9<l['action']['t']<189.3 or 208<l['action']['t']<219]
            rows.append(r)
    return rows
def report54(rows):
    for k in sorted(set(d['v'][0] for d in rows)):
        a=[d for d in rows if d['v'][0]==k]
        print(k,len(a),[sum(r['t']>=t for r in a)for t in (185,190,209,220,248,260)],Counter((round(r['err'][0]['t'],1),r['err'][0]['reason']) for r in a if r['err']).most_common(2))
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(6) as ex:
        for i,group in enumerate(ex.map(test54,range(32))):
            rows+=group
            if i%4==3:save('v8_swipe54',rows)
    report54(rows)
