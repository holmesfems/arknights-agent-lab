"""Research only: shorten initial, uninterrupted summoned walks. Reroutes stay vanilla."""
from goal5_corner import corners,Clock,squad,DEST,json,dist
from battle_stage import TILES,SOLDIER
from concurrent.futures import ProcessPoolExecutor
from run50 import SEEDS
from collections import Counter

class Turning(Clock):
    preserve=False
    def spawn(self,i,key,route,*,wave=False):
        super().spawn(i,key,route,wave=wave)
        e=self.enemies[i]
        if not self.early or e['name']!=SOLDIER or len(e['_steps'])!=1:return
        steps=list(reversed(e['_path']))
        if not steps or any(k!='MOVE' for k,_,_ in steps) or any(d is not None for _,_,d in steps[:-1]):return
        nodes=[e['pos']]+[p for _,p,_ in steps]
        if any(p in self.stage.walls or TILES.get(p,{}).get('passableMask')!='ALL' for p in nodes):return
        path=corners(nodes,limit=self.limit_nodes)
        if path==nodes:return
        e['_path']=[('MOVE',p,steps[-1][-1] if j==len(path)-1 else None)
                    for j,p in enumerate(path) if j][::-1]
        if not self.preserve:
            e['remaining']=sum(dist(a,b) for a,b in zip(path,path[1:]))
        self.record('corner_path',id=i,path=path)

def trial(task):
    mode,delay,seed=task
    b=Turning(dict(squad.inputs(),seed=seed,model=dict(soldier_wait_f=0 if mode=='old' else 42)))
    b.early=mode.startswith('entry')
    b.preserve=mode.endswith('_grid_score')
    b.limit_nodes=2 if mode.startswith('entry2') else None
    b.mode='floor';b.fish_cost=2;b.delay=delay;b.calls=[]
    result=b.run(330)
    paths=[x for x in b.log if x['event']=='corner_path']
    return dict(mode=mode,delay=delay,seed=seed,outcome=result['outcome'],stop=b.t,kills=b.kills,
        first=b.leaks[:1],error=b.errors[:1],changes=len(paths),sample=paths[:1] if seed==0 else [],
        early_kills=[[round(x['t'],3),x['id']] for x in b.log if x['event']=='kill' and x['t']<42],
        aims=[[round(x['t'],3),x['targets']] for x in b.log if x['event']=='attack' and
              x['name']==squad.MANTRA and 27<x['t']<31])
if __name__=='__main__':
    tasks=[(m,d,s) for m in ('old','grid','entry','entry2','entry2_grid_score') for d in ('base','keep') for s in (50002,*SEEDS)]
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(trial,tasks,chunksize=2))
    (DEST/'corner_replay.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    for m,d,s in tasks:
        if s==0:
            a=[r for r in rows if (r['mode'],r['delay'])==(m,d)]
            print(m,d,Counter(r['outcome'] for r in a),Counter(r['first'][0]['id'] if r['first'] else None for r in a),a[1]['changes'],a[1]['aims'])
