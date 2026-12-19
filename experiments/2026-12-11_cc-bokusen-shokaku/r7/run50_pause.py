"""Run50: after a paralyzed melee attack, separate release from movement."""
from run50_geometry import Geometry, squad, r6, DEST, SEEDS, ProcessPoolExecutor, product
from collections import Counter
from math import dist

F,M='浪裏玄跳','抜山'

class Pause(Geometry):
    def hostile(self,e):
        n=e['name']
        if n not in self.delay:
            return super().hostile(e)
        start=len(self.log)
        super().hostile(e)
        if self.track and any(x['event']=='cancel' and x['id']==e['id'] for x in self.log[start:]):
            row=dict(t=self.t,id=e['id'],name=n,block=e['block'],pos=e['pos'])
            self.trace.append(row)
            self.latest[e['id']]=row

    def advance(self,dt):
        if not self.track: return super().advance(dt)
        prev={i:self.enemies[i]['pos'] for i in self.latest if i in self.enemies}
        result=super().advance(dt)
        for i,p in prev.items():
            e=self.enemies.get(i)
            if not e or not e['pos'] or not p: continue
            row=self.latest[i]
            if e['block'] is None and 'free' not in row: row['free']=self.t
            if e['block'] is None and dist(p,e['pos'])>1e-7 and 'move' not in row:
                row.update(move=self.t,step=dist(p,e['pos']))
        return result

def run(task):
    f,m,seed,*wind=task
    b=Pause(dict(squad.inputs(),seed=seed,model=dict(coin_interval=52/30)))
    if wind: b.enemy_windup_f={F:14,M:18}
    b.mode='floor'
    b.fish_cost=2
    b.base_retry=True
    b.pause_f=22
    b.pair=[]
    b.captures=[]
    b.snap_to_center=False
    b.delay=b.enemy_cancel_f={F:f,M:m}
    b.track=seed==50002
    b.trace=[]
    b.latest={}
    r=b.run(330)
    win=r['outcome']=='VICTORY' and (b.done,b.kills,b.life)==(71,57,1) and not (b.errors or b.leaks)
    return dict(fish=f,mountain=m,seed=seed,win=win,done=b.done,stop=b.t,leaks=b.leaks,errors=b.errors,
                trace=b.trace,events=[x for x in b.log if x['event'] in ('block','unblock','kill','leak','burst') and x.get('id') in (45,46,49,50,82)] if b.track else [])

if __name__=='__main__':
    combos=[(111,111),(22,111),(111,22),(22,22),(15,15),(30,30)]
    tasks=[(f,m,s) for (f,m),s in product(combos,(50002,*SEEDS))]
    import sys
    extra='--wind' in sys.argv
    if extra: tasks=[(*t,True) for t in tasks]
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(run,tasks))
    r6.save(DEST/('pause_wind.json' if extra else 'pause.json'),rows,True)
    for i in range(0,len(rows),25):
        g=rows[i:i+25]
        x=g[0]
        print(tasks[i],sum(y['win'] for y in g),Counter(y['leaks'][0]['id'] if y['leaks'] else y['win'] for y in g),x['stop'],x['leaks'])

