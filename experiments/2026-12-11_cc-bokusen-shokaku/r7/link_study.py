"""Offline ablation. No change to R7 defaults."""
from model import Model,r6,OUT
from concurrent.futures import ProcessPoolExecutor
from collections import Counter

# From links.jpg, indexed by action order.
def labels(name):
    return 'UUUUUUULUUUDUU'

def direction(row):
    if not row.get('auto'):return '-'
    x,y=row['q']
    u,v=row['auto']
    return {(0,-1):'U',(0,1):'D',(1,0):'R',(-1,0):'L'}[u-x,v-y]

def simulate(args):
    plan,near,d=args
    b=Model(plan,delay=d,ordered_stones=not near)
    result=b.run(175)
    return dict(seq=''.join(map(direction,b.checks)),until=b.t,status=result['outcome'],
                done=b.done,kills=b.kills,error=b.errors[:1],leak=b.leaks[:1])

def study():
    observed={p.stem:r6.read(p) for p in sorted((OUT/'observed').glob('G3A??.json'))}
    archive={p.stem:r6.read(p) for root in (r6.HERE,OUT) for p in sorted((root/'inputs').glob('*.json'))}
    archive['bridge']=r6.read(r6.HERE/'plans/bridge.json')
    jobs={(group,str(d)+('near' if near else 'order'),name):(p,near,d)
          for group,plans in [('observed',observed),('archive',archive)]
          for name,p in plans.items() for d in ([0,1,3,5,7,8,10,12] if group=='observed' else [0])
          for near in (True,False)}
    out={}
    with ProcessPoolExecutor(max_workers=4) as pool:
        for (group,key,name),row in zip(jobs,pool.map(simulate,jobs.values())):
            out.setdefault(group,{}).setdefault(key,{})[name]=row
    for key,rows in out['observed'].items():
        errors=Counter(i for name,v in rows.items() for i,(x,y) in enumerate(zip(labels(name),v['seq']),1) if x!='?' and x!=y)
        total=sum(x!='?' for name,v in rows.items() for x in labels(name)[:len(v['seq'])])
        print(key,total-sum(errors.values()),total,dict(errors),sum(r['until']>=120 for r in rows.values()))
    for name,a in out['archive']['0near'].items():
        b=out['archive']['0order'][name]
        if a!=b:print(name,[(r['until'],r['done'],r['kills']) for r in [a,b]])
    r6.save(OUT/'link_delay.json',out,True)

if __name__=='__main__':study()

