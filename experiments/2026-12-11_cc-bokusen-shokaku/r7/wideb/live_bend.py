"""Compare continuous terrain reroutes and corner entry with observed post-print turns."""
from live_compare import *
from math import dist
from dp_panel import ProcessPoolExecutor
from replay import ReturnStage
class Bend(ReturnStage):
    def _terrain_changed(self,e):
        added=self.walls-e['_walls']
        super()._terrain_changed(e)
        if not added or e['air']:return
        path=e['_path']
        if len(path)<2 or any(x[0]!='MOVE' for x in path[-2:]):return
        p=e['pos']
        a=path[-1][1]
        b=path[-2][1]
        if self.direct and path[-1][2] is None and dist(p,a)+dist(p,b)<=dist(a,b)+1e-7:
            path.pop()
            e['remaining']-=2*dist(p,a)
        if not self.corner:return
        for j in range(len(path)-1,0,-1):
            _,q,done=path[j]
            if done is not None or path[j-1][0]!='MOVE':break
            r=path[j-1][1]
            if dist(q,r)>1.000001:break
            if dist(p,q)>.5 and abs(sum((v-u)*(w-v) for u,v,w in zip(p,q,r)))<1e-7:
                m=tuple(v+(u-v)*self.corner/dist(p,q) for u,v in zip(p,q))
                path[j]=('MOVE',m,None)
                e['remaining']+=dist(p,m)+dist(m,r)-dist(p,q)-dist(q,r)
                break
            p=q
def test(job):
    k,d,c,*opts=job
    obs,_=align_ready(rows(k))
    steps=[x for x in obs if x['op'] not in ('run','until')][:34]
    a=[dict(e,t=x['game_t']) for i,(e,x) in enumerate(zip(T['events'],steps))]
    b=start(dict(T,events=a),1791,'launch')
    b.stage.__class__=Bend
    b.stage.direct=d;b.stage.corner=c
    if opts:
        b.run(500,pause=100.4)
        for e in b.enemies.values():
            if e['name']!='挟潮・来':continue
            e['radius']+=opts[0]
            path=e['_path']
            if len(opts)>2 and path:
                p=e['pos']
                q=path[-1][1]
                if dist(p,q)>opts[2] and dist(p,q)>0:
                    e['pos']=tuple(v+(u-v)*opts[2]/dist(p,q) for u,v in zip(q,p))
                    e['remaining']-=opts[2]
            if opts[1] and len(path)>=3:
                for j in range(len(path)-1,1,-1):
                    u,v,w=[path[z][1] for z in (j,j-1,j-2)]
                    if not all(isinstance(x,tuple) for x in (u,v,w)):continue
                    if abs(dist(u,v)-dist((0,0),(1,.5)))<1e-7 and dist(v,w)==1:
                        while j>=2 and dist(path[j-1][1],path[j-2][1])==1 and path[j-1][2] is None:
                            del path[j-1]
                            j-=1
                        if opts[1]==2:
                            x,y=path[j-1][1]
                            if u[1]==y-.5:
                                path[j-1]=('MOVE',(x,u[1]),None)
                        break
    b.run(500,pause=108.05)
    xy=[tuple(round(v,2) for v in b.enemies[i]['pos']) for i in (7,9,11) if i in b.enemies]
    if b.t>107:b.run(500,pause=118.56)
    hits=[(x['t'],x['source']) for x in b.log if x['event']=='hit' and x['target']==a[8]['name'] and x['t']>90]
    return k,d,c,xy,b.kills,hits,b.errors[:1]
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=list(pool.map(test,[(k,d,c) for k in (59,60,61,62,64) for d in (False,True) for c in (0,.5)]))
    for row in data:print(row)
    (HERE/'live_bend.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
