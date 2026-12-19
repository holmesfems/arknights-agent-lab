"""Early Texas and leftward cat, then bank the last fortune."""
from bank41 import *
def joint42(variant=33,*,ex=186.,exit=188.79,stun=149.66,c4=None,four=None,bp=104.7,mt=133.17,an=134.81,asc3=195.95,**kw):
    p=bank41(**dict(dict(write=219.3,i=223.03,cut=231.35),**kw))
    if variant==0:return p
    cat4=c4 or (171.54 if variant==33 else 171.89)
    coords=four or ((6,0) if variant==33 else (7,0))
    r=jp33(30,ts=stun,tx=150.93,kc=167.26,exit2=ex,four=coords,c4=cat4,kt=bp,late=max(169.39,bp+64.66),m=mt,a=an)
    actions=[v for v in r['events']if v['t']<184]
    for v in actions:
        if v.get('name')==T and v['op']=='deploy'and v['t']>135:v['t']=144.87
    p['events']=actions+[v for v in p['events']if v['t']>184]
    for v in p['events']:
        if 184<v['t']<200:
            if v.get('name')==ASH:v['t']=ex
            if v.get('name')==CLOSURE:
                v['t']=dict(deploy=ex+.02,skill=ex+.11,retreat=exit)[v['op']]
            if v.get('value')=='Center':v['t']=ex+.04
            if v.get('name')==INES:v['t']=exit+(.11 if v['op']=='skill'else .01)
            if v.get('name')==ASC:v['t']=asc3
    p['events'].sort(key=lambda v:v['t'])
    return p
def eval42(z):
    ver,seed=z
    p=joint42(ver)
    a=sim16(p,seed,413,Corner27)
    r=stat36(a,z)
    r['bind']=[round(l['t'],2)for l in a.log if l['event']=='ethan_bind'and l['t']<161.8 and l['id']==19]
    r['cost']=[(round(z['action']['t'],2),z['before']['dp'])for z in a.actions if 207<z['action']['t']<245]
    r['late']=[(l['t'],l['id'])for l in a.log if l['event']=='spawn'and l['name']=='餉事' and l['t']>195]
    return r
def brief42(rows):
    for k in sorted(set(q['v'][0]for q in rows)):
        u=[q for q in rows if q['v'][0]==k]
        print(k,len(u),Counter((int(q['t']//10)*10,q['err'][0]['reason']if q['err']else '-')for q in u))
        print(max(u,key=rank40))
if __name__=='__main__':
    rows=[]
    jobs=list(product([32,33,0],range(64)))
    random.Random(42).shuffle(jobs)
    with ProcessPoolExecutor(6)as pool:
        for q in pool.map(eval42,jobs,chunksize=2):
            rows.append(q)
            if not len(rows)%32:save('v8_joint42',rows)
    save('v8_joint42',rows)
    brief42(rows)
