"""Offline turn and target selection ablations. No observed positions in combat."""
from goal5_corner_replay import Turning,DEST,squad,dist,json
from block_rules import route_score
from concurrent.futures import ProcessPoolExecutor
from run50 import SEEDS
class Audit(Turning):
    def spawn(self,i,key,route,*,wave=False):
        super().spawn(i,key,route,wave=wave)
        e=self.enemies[i]
        if e['name']=='真面目な「クヒツム」':
            e['_wait']+=self.lag/30
            # Test delays at explicit route points, never at automatic path nodes.
            steps=[]
            p=e['pos']
            for i,(kind,q,done) in enumerate(reversed(e['_path'])):
                steps.append((kind,q,done))
                if kind=='MOVE' and done is not None and i+1<len(e['_path']):
                    k,v,_=e['_path'][-2-i]
                    reverse=k=='MOVE' and sum((b-a)*(c-b) for a,b,c in zip(p,q,v))<0
                    frames=self.fold if reverse else self.point
                    if frames:steps.append(('WAIT_FOR_SECONDS',frames/30,None))
                if kind=='MOVE':p=q
            e['_path']=steps[::-1]

    def attack(self,u):
        n=len(self.log)
        super().attack(u)
        if u['name']!=squad.MANTRA:return
        for x in self.log[n:]:
            if x['event']=='attack':
                rows=[]
                for e in self.visible():
                    rows.append([e['id'],self.in_range(e,u),*[round(z,4) for z in (*e['pos'],e['remaining'],route_score(e,self.stage.walls))]])
                self.trace.append([round(self.t,4),x['targets'],rows])
def simulate(mode,project=None,seed=0,lag=0,point=0,fold=0):
    cfg=dict(soldier_wait_f=42)
    if project is not None:
        cfg['project_route']=project
    b=Audit(dict(squad.inputs(),seed=seed,model=cfg))
    b.lag=lag;b.point=point;b.fold=fold
    b.mode='floor';b.fish_cost=2;b.delay='keep';b.calls=[];b.trace=[]
    b.early=mode!='grid';b.preserve=mode=='preserve';b.limit_nodes=2
    b.run(33)
    return b

def evaluate(task):
    mode,project,seed,lag,point,fold=task
    b=simulate(*task)
    assert not b.errors
    return dict(mode=mode,project=project,seed=seed,lag=lag,point=point,fold=fold,
                trace=[(t,x,y if seed==0 else []) for t,x,y in b.trace if 19<t<31],
                kills=[[round(x['t'],4),x['id']] for x in b.log if x['event']=='kill' and x['id']<len(squad.DATA['spawns'])])

def boundary():
    data=json.loads((DEST/'turn_film.json').read_text())
    films=json.loads((DEST/'corner_film.json').read_text())
    run=json.loads((DEST/'soldier_route.json').read_text())
    output={}
    for k,d in data.items():
        if k=='R4':continue
        pos=({x['j']:x['B']['xy'] for x in run['rows'] if x['B']} if k=='R5'
             else {r[0]:r[3] for r in films[k[1:]]})
        # x>=5.4 and y>4.6 are both required to select walker + centre.
        output[k]=[[j,t,round(4.5+(x+52-960)/132,5),pos[j][1]]
                   for j,t,x,w in d['rows'] if j in pos and 29.2<t<29.55]
    return output

if __name__=='__main__':
    tasks=[(m,p,s,0,0,0) for m in ('grid','entry','preserve') for p in (True,False) for s in (50002,*SEEDS)]
    tasks+=[('entry',True,0,lag,0,0) for lag in range(1,7)]
    tasks+=[('entry',True,0,0,p,f) for p in range(7) for f in (0,4) if p or f]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(evaluate,tasks,chunksize=5))
    (DEST/'turn.json').write_text(json.dumps(dict(boundary=boundary(),results=rows),separators=(',',':')),'utf8')
    from collections import Counter
    for i in range(0,150,25):
        print(tasks[i][:2],Counter(tuple(tuple(x) for t,x,y in r['trace'] if 27<t<30) for r in rows[i:i+25]))

