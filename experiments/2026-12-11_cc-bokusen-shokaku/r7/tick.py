"""Paired S3 tick-phase replay. No changes to archived simulator defaults."""
from model import before_accuracy
from trago import Probe, OUT, r6, finish, offset
from concurrent.futures import ProcessPoolExecutor
from collections import Counter

class TickProbe(Probe):
    first_tick_f=30
    def __init__(self,plan,*args,**kwargs):
        super().__init__(before_accuracy(plan),*args,**kwargs)
        self.plan=plan
    def nerve(self,e,value,u):
        old=e['mark']
        super().nerve(e,value,u)
        if not old and e['mark'] and self.first_tick_f!=30:
            # Preserve the underlying one-second recurrence and burst reset.
            e['mark']=self.t+self.first_tick_f/30-1e-7

def detail(b):
    row=finish(b)
    names={x['id']:x['name'] for x in b.log if x['event']=='spawn'}
    row['bursts']=[(x['t'],names.get(x['id']),r6.cell(x['pos'])) for x in b.log
                   if x['event']=='burst' and x['t']>105]
    row['hits']=[(x['t'],x['hp']) for x in b.log if x['event']=='hit'
                  and x['target']==b.cage_name((6,3)) and x['t']>105]
    return row

def trial(path):
    p=r6.read(path)
    rows=[]
    for f in (30,1,2,3):
        for policy in ('default','aim','wind17','no_cancel'):
            b=TickProbe(p)
            b.first_tick_f=f
            b.cfg.update({'aim':dict(retaliate_aim=True),'wind17':dict(windup=17/30),
                          'no_cancel':dict(retaliate_cancel=False)}.get(policy,{}))
            rows.append(dict(mode=policy,f=f,**detail(b)))
    # Diagnostic only: same state and path perturbations as the p2 comparison.
    a=TickProbe(p)
    a.run(119.55,pause=104.6)
    a.cfg['retaliate_cancel']=False
    a.run(119.55,pause=108.57)
    for f in (30,1,2,3):
        for wind in (9,15,17):
            b=a.fork(p)
            b.first_tick_f=f
            b.cfg.update(retaliate_cancel=True,windup=wind/30)
            for e in b.visible():
                if e['name']=='挟潮・来':offset(e,1)
                if e['name']=='浪裏玄跳' and e['pos'][1]<1:offset(e,.2)
            rows.append(dict(mode='diag'+str(wind),f=f,**detail(b)))
    return path.stem,rows

def archive(path):
    p=r6.read(path)
    out={}
    for f in (30,2):
        b=TickProbe(p)
        b.first_tick_f=f
        r=b.run(210)
        out[f]=[r['outcome'],round(b.t,4),b.kills,b.done]
    return path.stem,out

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        d=dict(pool.map(trial,sorted((OUT/'observed').glob('G3A??.json'))))
        r6.save(OUT/'tick.json',d)
        paths=sorted((r6.HERE/'inputs').glob('*.json'))
        paths+=[r6.HERE/'plans/bridge.json',*sorted((OUT/'inputs').glob('*.json'))]
        old=dict(pool.map(archive,paths))
        assert len(old)==len(paths)
        r6.save(OUT/'tick_archive.json',old,True)
        for f in (30,2):print(f,Counter(tuple(r[f][:2]) for r in old.values()))

