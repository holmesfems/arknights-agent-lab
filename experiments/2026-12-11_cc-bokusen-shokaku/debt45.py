"""Shorten debt incurred by Texas. Hold the final fortune through the end."""
from gate44 import *
def p45(variant=33,*,tx=146.99,tt=150.10,off=151.35,et=161.86,kl=169.4,kt=104.7,exit=188.69,ex=186.,start=208.9,knife=212.16,flag=238.21,**kw):
    p=p43(variant,**dict(dict(et=et,kl=kl,bp=kt,exit=exit,ex=ex,start=start,knife=knife,flag=flag,leave=flag-.05),**kw))
    for s in p['events']:
        if 144<s['t']<160:
            if s.get('name')==T:s['t']=dict(deploy=tx,skill=tt,retreat=off)[s['op']]
            if s.get('name')==ASH:s['t']=off+(.03 if s['op']=='deploy'else .14)
    p['events'].sort(key=lambda v:v['t'])
    return p
v45=[(147.94,150.44,151.64),(146.96,150.10,151.31),(148.78,151.20,152.46),(145.98,149.92,150.97)]
def make45(j=0,**kw):
    tx,tt,off=v45[j]
    return p45(**dict(dict(tx=tx,tt=tt,off=off,kl=169.9,c4=171.68),**kw))
def job45(seed):
    b=sim16(make45(),seed,144,Corner27)
    if b.errors or b.leaks:return [stat36(b,[-1,seed])]
    rows=[]
    for j in range(len(v45)):
        a=fork34(b,make45(j),185)
        if a.errors or a.leaks:rows.append(stat36(a,(j,seed)));continue
        for leave in [188.69,188.8,188.96]:
            p=make45(j,exit=leave)
            c=fork34(a,p,313)
            r=stat36(c,(j,seed,leave))
            r.update(ledger=[(round(z['action']['t'],2),z['before']['dp'])for z in c.actions if 206<z['action']['t']<240],hand=c.stage.hand)
            rows.append(r)
    return rows
def show45(r):
    for j in range(len(v45)):
        s=[d for d in r if d['v'][0]==j]
        print(j,len(s),Counter((int(d['t']//10),d['err'][0]['reason']if d['err']else '')for d in s))
    print(max(r,key=lambda d:(d['t'],not d['err'],d['k'])))
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(6)as ex:
        for i,group in enumerate(ex.map(job45,range(64))):
            rows+=group
            if i%6==5:save('v8_debt45',rows)
    save('v8_debt45',rows);show45(rows)
