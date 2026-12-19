"""Counterfactual controls on opening contact. No changes to HP, clock or collision."""
from joint import *
from copy import deepcopy

class BindStudy(Study):
    offset=0
    def _shadow_segment(self,u,start,end,seen,offset):
        before=set(seen)
        super()._shadow_segment(u,start,end,seen,offset)
        # Perturb only expiry of the root applied by the starting disk.
        if start==end and offset==0:
            for i in seen-before:
                if i in self.enemies:
                    self.enemies[i]['bind']+=self.offset/30

def check(task):
    mode,seed=task
    cfg=dict(recall_flight=mode=='world',enemy_contact='base',air_windup_f=None)
    b=BindStudy(dict(squad.inputs(),seed=seed,model=cfg))
    b.mode='floor'
    b.fish_cost=2
    b.trace=True
    b.run(330,pause=145.5)
    rows=[]
    for change in ((0,-1) if mode=='world' else (0,1)):
        x=deepcopy(b)
        if mode=='instant' and change:
            # Instant uses a single segment. Test a one-frame extension on all its hits.
            x.offset=0
            x.run(330,pause=145.62)
            for hit in x.log:
                if hit['event']=='recall_hit' and hit['t']>=145.5 and hit['target'] in x.enemies:
                    x.enemies[hit['target']]['bind']+=change/30
        else:
            x.offset=change
        x.run(330,pause=173.1)
        state={i:[e['pos'],e['bind']] for i,e in x.enemies.items() if i in (27,30,31,34)}
        x.offset=0
        r=x.run(330)
        rows.append(dict(mode=mode,seed=seed,change=change,state=state,result=r['outcome'],
            end=x.t,leak=x.leaks[:1],errors=x.errors[:1],events=[e for e in x.log if
            (e['event'] in ('burst','block','capture','cancel','cage_heal') and 173.09<=e['t']<174.01)
            or (e['event']=='recall_hit' and 145.5<=e['t']<146)]))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=sum(pool.map(check,product(('world','instant'),(50002,*SEEDS))),[])
    r6.save(OUT/'joint_bind.json',rows,True)
    print(Counter((r['mode'],r['change'],r['result']) for r in rows))

