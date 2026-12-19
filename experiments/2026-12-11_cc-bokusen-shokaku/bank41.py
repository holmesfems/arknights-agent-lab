"""Recast Ines, write stolen fortune after print 6, then bank the other one.
The operating sequence is feasible only if Myrtle can be deployed with >=9 DP.
"""
from hold40 import *
def bank41(*,i=221.19,write=221.03,cut=230.65,leave=238.14,flag=238.21,bag=246.30,**kw):
    p=hold40(where=(9,4),come=write,i6=i,**kw)
    for v in p['events']:
        n=v.get('name')
        if n==M and 235<v['t']<249:
            v['t']=dict(deploy=flag,skill=flag+.11,retreat=bag)[v['op']]
        if n==BAG and v['op']=='deploy'and v['t']>238:v['t']=bag+.05
        if n==INES and v['op']=='retreat'and 230<v['t']<245:v['t']=leave
    if cut:p['events'].append(dev(cut,'Knife',0,0))
    p['events'].sort(key=lambda v:v['t'])
    return p
def scan41(o):
    i,w=o
    if i<w:i,w=w,i
    a=sim16(bank41(i=i,write=w),5,226,Corner27)
    rows=[]
    for t in (229.6,230.47,231.35,232.62,233.71):
        p=bank41(i=i,write=w,cut=t)
        b=fork34(a,p,237)
        if b.errors:continue
        for flag in (237.6,238.23,238.8,239.19,239.63,240.11):
            v=dict(i=i,write=w,cut=t,leave=flag-.05,flag=flag)
            c=fork34(b,bank41(**v),249)
            if c.errors:continue
            rows.append(dict(**v,rem=c.dp,ledger=[(round(z['action']['t'],1),z['before']['dp'])for z in c.actions if z['action']['t']>=226]))
    return rows
if __name__=='__main__':
    cases=list(product([220.99,221.47,222.1,223.03,223.84,224.63],[219.3,220.75]))
    with ProcessPoolExecutor(5)as pool:rows=[q for out in pool.map(scan41,cases)for q in out]
    save('v8_bank41',rows)
    print(len(rows));print(rows[:1])
