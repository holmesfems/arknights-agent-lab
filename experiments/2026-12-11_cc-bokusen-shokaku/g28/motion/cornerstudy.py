"""Rejected combination of collinear reversal, corner entry and target radius."""
import sys
from turn_audit import *
def bend(self,e):
    added=self.walls-e['_walls']
    reverse_here(self,e)
    if not added or e["air"]:return
    path=e["_path"]
    p=e["pos"]
    for j in range(len(path)-1,0,-1):
        _,q,done=path[j]
        if done is not None or path[j-1][0]!="MOVE":break
        r=path[j-1][1]
        if dist(q,r)>1.000001:break
        if dist(p,q)>.5 and abs(sum((v-u)*(w-v) for u,v,w in zip(p,q,r)))<1e-7:
            start=tuple(v+(u-v)*.5/dist(p,q) for u,v in zip(p,q))
            step=tuple(w-v for v,w in zip(q,r))
            n=1
            while j>n and path[j-n][2] is None and path[j-n-1][0]=="MOVE" and tuple(w-v for v,w in zip(path[j-n][1],path[j-n-1][1]))==step:n+=1
            end=path[j-n][1]
            for i in range(n):
                path[j-i]=("MOVE",tuple(a+(b-a)*i/n for a,b in zip(start,end)),None)
            e["remaining"]+=dist(start,end)-n-.5
            break
        p=q

def trial(k,func,radius):
    class Trial(f.Base):
        def hostile_distance(self,e,u):
            return super().hostile_distance(e,u)-(radius if u.get("name") in self.units and not e["coins"] else 0)
        def hostile(self,e):
            if e["name"]==stage.WRITER and f.battle.TRAG in self.units:
                d=dist(e["pos"],self.units[f.battle.TRAG]["pos"])
                near.append((round(d,3),self.t,e['id'],[round(a,2) for a in e["pos"]]))
            super().hostile(e)
    configure(Trial,"direct-retry")
    near=[]
    p=json.loads(Path(f"r6/inputs/G3A0{k}.json").read_text("utf8"))
    with patch.object(stage.BaseStage,"_terrain_changed",func):
        b=Trial(p,False)
        r=b.run({3:113.55,4:113.55,5:117.99,6:119.55}[k],[],30)
    print(k,func.__name__,radius,b.t,b.kills,min(near),[(x['t'],x['source']) for x in r['log'] if x['event']=='hit' and x.get('target')==f.battle.TRAG and x['t']>99],str(r['errors'])[:70])
if __name__=="__main__":
 if "--benchmark" in sys.argv:
    import benchmark
    prev=f.Base.hostile_distance
    def contact(self,e,u):
        return prev(self,e,u)-(.25 if u.get("name") in self.units and not e["coins"] else 0)
    with patch.object(stage.BaseStage,"_terrain_changed",bend), patch.object(f.Base,"hostile_distance",contact):
        data=benchmark.run("direct-retry")
    Path(sys.argv[1]).write_text(json.dumps(data,ensure_ascii=False),"utf8")
    sys.exit()
 for k in range(3,7):
    for func,r in [(original,0),(reverse_here,0),(bend,0),(bend,.25)]:trial(k,func,r)
