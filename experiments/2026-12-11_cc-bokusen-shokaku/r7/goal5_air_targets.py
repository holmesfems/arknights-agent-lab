from goal5_air_gap import Clock,MANTRA,squad,SEEDS,S,thirteen,DEST,ProcessPoolExecutor,Counter,json
from math import dist

class Probe(Clock):
    def in_range(self,e,u):
        # Counterfactual geometry only. Do not change other operators or S3 effects.
        if not self.margin or u['name']!=MANTRA or not u['active']:
            return super().in_range(e,u)
        x,y=e['pos']
        return any(max(0,abs(x-a)-.5)**2+max(0,abs(y-b)-.5)**2<=(self.margin+1e-7)**2
                   for a,b in u['area'])

    def attack(self,u):
        old=u["next"]
        super().attack(u)
        if u["name"]==MANTRA and u['next']!=old and u['active']:
            self.aim.append([round(self.t,4),self.log[-1].get('targets'),self.positions()])
        if u["name"]=='トラゴーディア' and u['next']!=old:
            self.trag.append([round(self.t,4),self.log[-1].get('targets')])

    def positions(self):
        return {e['id']:[round(x,4) for x in e['pos']] for e in self.visible()}

    def jump(self,e,m):
        n=len(self.pending)
        super().jump(e,m)
        if len(self.pending)==n+2:
            dst=self.pending[-1][-1][0]
            self.pairs.append([round(self.t,4),e['id'],dst['id'],round(dist(e['pos'],dst['pos']),4),self.positions()])

def run(task):
    k,seed,wait,*extra=task
    b=Probe(dict(squad.inputs() if k==50 else thirteen(k)[0],seed=seed))
    b.mode='deployment'
    b.fish_cost=2
    b.delay='keep'
    b.soldier_wait_f=wait
    b.margin=extra[0] if extra else None
    b.trag=[]
    b.calls=[];b.aim=[];b.pairs=[]
    b.run(33)
    assert not b.errors
    return dict(task=task,aim=[a for a in b.aim if 20<a[0]<31],pairs=b.pairs,
                trag=[x for x in b.trag if 26<x[0]<31],upper=[x for x in b.log if x.get("target")==1 and x["event"]=="hit" and x["t"]>26],
                kills=[[round(x['t'],4),x['id']] for x in b.log if x['event']=='kill'])

if __name__=='__main__':
    tasks=[(50,0,w) for w in range(46)]
    tasks.extend((50,s,w) for w in (0,15,36) for s in (50002,*SEEDS) if s!=0)
    tasks.extend((50,s,42,m) for s in (50002,*SEEDS) for m in (None,.18))
    with ProcessPoolExecutor(max_workers=4) as p:
        rows=list(p.map(run,tasks,chunksize=4))
    (DEST/'air_targets.json').write_text(json.dumps(rows,separators=(',',':')),'utf8')
    for w in (0,15,36):
        sub=[r for r in rows if r['task'][2]==w]
        print(w,Counter(tuple(x[2] for x in r['pairs'][:2]) for r in sub),
              Counter(next(x[0] for x in r['kills'] if x[1]==1) for r in sub))

