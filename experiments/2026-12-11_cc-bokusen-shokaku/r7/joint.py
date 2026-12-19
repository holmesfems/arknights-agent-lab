"""Factorial contact / shadow test. Only the clock control adds empty updates."""
from utility import Trial,SEEDS,squad,thirteen,S,OUT,r6,ProcessPoolExecutor,Counter
from math import ceil,dist
from itertools import product
from statistics import mean
from battle import DATA
MODES=('instant','empty','world','local')
PROFILE=('base','air','regular','both','coins','both39')
class Study(Trial):
    empty=False
    def recall(self,u):
        if self.empty and self.beacon is not None:
            n=max(1,ceil(dist(self.beacon,u['pos'])*3))
            self.extra_ticks=[self.t+i/30 for i in range(1,n+1)]
        super().recall(u)
    @property
    def cast_deadlines(self):
        return super().cast_deadlines+[t for t in getattr(self,'extra_ticks',()) if t>self.t+1e-7]

def build(k,mode,profile,seed):
    p=squad.inputs() if k==50 else thirteen(k)[0]
    cfg=dict(p.get('model',{}),recall_flight=mode in ('world','local'),shadow_local=mode=='local',
             air_margin=.25 if profile.removesuffix('39')=='air' else 0,
             enemy_contact='base' if profile.removesuffix('39')=='air' else profile.removesuffix('39'),
             air_windup_f=39 if profile.endswith('39') else None)
    b=Study(dict(p,seed=seed,model=cfg))
    b.empty=mode=='empty'
    b.mode='floor' if k==50 else 'deployment'
    b.fish_cost=2
    b.trace=False
    return b

def one(task):
    k,m,p,s=task
    b=build(*task)
    if k==50:
        obs={a[0]:a[2:] for a in r6.read(OUT.parent/'g25_run50'/'observed.json')['observations']}
    else:
        obs={o['t']:[o['kills'],o['dp'],o['slots']] for o in thirteen(k)[1] if o['life']==1}
    r=b.run(330 if k==50 else 134,samples=sorted(t for t in obs if t<=105.91))
    diffs=[]
    for x in b.frames:
        if x['t'] in obs and x['t']<=105.91:
            diffs.append([abs(a-v) if a is not None else None for a,v in zip(obs[x['t']],[x['kills'],int(x['dp']),x['slots']])])
    mae=[round(mean(a for a in col if a is not None),4) for col in zip(*diffs)]
    kills=[(x['id'],x['t']) for x in b.log if x['event']=='kill' and x['id']<len(DATA['spawns'])]
    return dict(k=k,mode=m,profile=p,seed=s,result=r['outcome'],stop=b.t,done=b.done,mae=mae,
        count=len(diffs),kills=kills[2:13],errors=b.errors[:1],leak=b.leaks[:1],deaths=b.deaths[:3],
        recall=[(x['t'],x['target']) for x in b.log if x['event']=='recall_hit'],
        cancels=[x['t'] for x in b.log if x['event']=='cancel' and x['id']==1 and x['t']<26])
if __name__=='__main__':
    tasks=list(product([50],MODES,PROFILE,[50002,*SEEDS]))+list(product(S,MODES,PROFILE,[0]))
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(one,tasks,chunksize=2))
    r6.save(OUT/'joint.json',rows,True)
    for m,p in product(MODES,PROFILE):
        rs=[x for x in rows if x['k']==50 and x['mode']==m and x['profile']==p]
        print(m,p,Counter(x['result'] for x in rs),rs[0]['mae'],rs[0]['cancels'])
