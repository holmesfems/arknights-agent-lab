"""Compare first-use discount vs no module. Costs, skills, and stage
events run from the start with each respective loadout. The Y1 timing
keeps SilverAsh until the actual JP46 three-DP checkpoint.
"""
from flame61 import *
def plan62(style=1,*,cat4=174.79,pair=None,trigger=185.0,loc=(7,1),
           gap=.53,turn=190.43,e1=161.69,c5=218.78,early=158.89,sw=61.07,
           txexit=157.29,e2=None,angle='down',cl=None,iv=75.11,iv4=108.92,
           **kw):
    t=trigger if not style else (186.76 if style==1 else trigger)
    if pair is None:pair=cat4-.015
    if e2 is None:e2=max(e1+55.64,217.33)
    p=f61(knife=pair,cat4=cat4,wave=t,withdraw=t+gap,enter=cl or t+gap+.02,tile=loc,
          turn_ft=angle,turn=turn,eta=e1,e2=e2,c5=c5,tx3=early-.03,txoff=txexit,iv=iv,iv4=iv4,**kw)
    for v in p['events']:
        if v.get('name')==ASH and v['op']=='retreat' and v['t']<80:v['t']=sw
    p['events'].sort(key=lambda v:v['t'])
    return p
kinds62=[Plain61,Flame61,Flame61,NoBuff61]
def info62(b,key):
    r=stat51(b,key)
    r.update(cats=[(round(l['t'],2),l['targets'])for l in b.log if l['event']=='trigger_cat' and l['t']>163],
            sp=[(l['id'],l['target']) for l in b.log if l['event']=='coin'and 185<l['t']<202],
            costs=[(round(a['action']['t'],2),a['before']['dp']) for a in b.actions if a['action']['op']in ('deploy','device')and 164<a['action']['t']<245])
    return r
def candidates62(args):
    style,seed=args
    model=kinds62[style]
    z=dict(style=style,gap=.22 if style==1 else .61)
    p=plan62(**z)
    a=sim16(p,seed,184,model)
    if not alive51(a):return [info62(a,(style,seed,None))]
    res=[]
    for xy in [(7,1),(6,0),(7,2),(4,0)]:
        q=plan62(loc=xy,**z)
        b=fork34(a,q,348)
        res.append(info62(b,(style,seed,xy)))
    return res
def report62(rows):
    for st in sorted(set(r['v'][0]for r in rows)):
        sub=[r for r in rows if r['v'][0]==st]
        for k in sorted(set(str(r['v'][2])for r in sub)):
            a=[r for r in sub if str(r['v'][2])==k]
            print(st,k,len(a),[sum(r['t']>=t for r in a)for t in (160,185,192,210,220,233,247,264,280,310,340)],Counter((r['err'][0]['reason']if r['err']else str(r['leak'][0][0]) if r['leak']else 'pass')for r in a).most_common(3))
    print(max(rows,key=rank57))
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(5) as ex:
        for z in ex.map(candidates62,[(s,n) for n in range(20)for s in (0,1)]):
            rows+=z
            save('v8_pine62_field',rows)
    report62(rows)
