"""Offline paired test of Mantra S3 attack clock. No change to R7 defaults."""
import json
from collections import Counter
from goal5_opening import Probe, S, thirteen, squad, DEST, SEEDS, MANTRA, ProcessPoolExecutor


class Clock(Probe):
    reverse=False

    def visible(self):
        units=super().visible()
        return list(reversed(list(units))) if self.reverse else units

    def jump(self,e,m):
        # Only change iteration order during nearest selection (ties).
        self.reverse=self.delay=='keep_reverse'
        try:
            super().jump(e,m)
        finally:
            self.reverse=False

    def cast(self,u):
        due=u['next']
        super().cast(u)
        if u['name']==MANTRA and self.load[MANTRA]==3:
            if self.delay in ('keep','keep_reverse'):
                u['next']=max(self.t,due)
            elif isinstance(self.delay,int):
                u['next']=self.t+self.delay/30


def measure(task):
    k,seed,delay=task
    plan=squad.inputs() if k==50 else thirteen(k)[0]
    b=Clock(dict(plan,seed=seed,model=dict(plan.get("model",{}),soldier_wait_f=0)))
    b.mode='deployment'
    b.calls=[]
    b.fish_cost=2
    b.delay=delay
    b.run(33)
    assert not b.errors,b.errors
    def events(name):
        return (x for x in b.log if x['event']==name)
    hits=[x for x in events('hit') if x['target']==1]
    def hp(t):
        return [x['hp'] for x in hits if x['t']<=t][-1]
    return dict(k=k,seed=seed,delay=delay,
        attacks=[[round(x['t'],4),x['targets']] for x in events('attack')
                 if x['name']==MANTRA and 19<=x['t']<25],
        arts=sum(x['amount'] for x in hits if 20.3<x['t']<24 and x['kind']=='arts' and x['source']==MANTRA),
        hp=[hp(t) for t in (24.5,28.5,29.5)],
        jumps=[[round(x['t'],4),x['origin'],x['dst']] for x in events('pair') if 26<x['t']<32],
        kills=[[round(x['t'],4),x['id']] for x in events('kill') if x['id']<len(squad.DATA['spawns'])])


if __name__=='__main__':
    tasks=[(k,s,d) for k in (50,*S) for d in ('base','keep') for s in (50002,*SEEDS)]
    tasks.extend((50,s,'keep_reverse') for s in (50002,*SEEDS))
    tasks.extend((50,0,f) for f in range(22))
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(measure,tasks,chunksize=5))
    (DEST/'air_gap.json').write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':')),'utf8')
    for k in (50,*S):
        for d in ('base','keep'):
            sub=[r for r in rows if r['k']==k and r['delay']==d]
            print(k,d,Counter(r['arts'] for r in sub),Counter(r['kills'][1][0] for r in sub),
                  Counter(r['kills'][2][0] if len(r['kills'])>2 else None for r in sub),
                  [sum(r['hp'][i]>0 for r in sub) for i in (1,2)])
