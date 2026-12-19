"""Post-inspection hypotheses. Does not edit the frozen parent or the first replay."""
from collections import Counter
from hashlib import sha256
from math import dist
from statistics import mean
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine import Run50, HERE, MANTRA, HOS, TRAG, TILES


class Revised(Run50):
    soldier_block=False
    pen_radius=.2
    reach=.3
    field_jump=True
    fly_delay=True

    def __init__(self,plan,diagnostic=False):
        super().__init__(plan,diagnostic)
        for p in self.spec[HOS]:
            p.update(defense=646,cd=66)
        self.cfg["reach"]=self.reach
        original=self.stage._enter

        def enter(e,cell,t):
            if e["name"]=="挟潮・来" and dist(e["pos"],cell)>self.pen_radius:
                return
            original(e,cell,t)
        self.stage._enter=enter

    def spawn(self,i,key,route,*,wave=False):
        super().spawn(i,key,route,wave=wave)
        e=self.enemies[i]
        if self.fly_delay and wave and TILES[e["pos"]]["tileKey"]=="tile_flystart":
            e["_wait"]=self.cfg["gate_delay"]

    def jump(self,e,m):
        if not self.field_jump:
            return super().jump(e,m)
        if self.t < e.get("jump_at",0) or not e.get("jumps"):
            return
        candidates=[o for o in self.visible() if o is not e and self.affected(o,m)]
        if not candidates:
            return
        other=min(candidates,key=lambda o:dist(o["pos"],e["pos"]))
        e["jumps"]-=1
        e["jump_at"]=self.t+m["p"]["chain_interval"]
        for target in (e,other):
            self.hit(MANTRA,target,m["atk"]*m["p"]["chain"],"element")


def replay(p,obs,i,changes=None,hz=10,diagnostic=False,detail=False):
    model=type("Alternative",(Revised,),changes or {})
    b=model(dict(p,seed=i),diagnostic)
    r=b.run(330,list(obs)+[105.8],hz)
    fs={x["t"]:x for x in r["frames"]}
    rows=[[t,v,[fs[t][k] for k in ("kills","dp","slots")]] for t,v in obs.items() if t in fs]
    summary=dict(seed=i,hz=hz,outcome=r["outcome"],end=b.t,kills=b.kills,life=b.life,
                 finish=b.finish,errors=r["errors"],first_leak=b.leaks[:1],
                 observations=len(rows),actions_due=sum(e["t"]<=b.t for e in p["events"]),
                 mae=[round(mean(abs(a[k]-b[k]) for _,a,b in rows),3) for k in range(3)],
                 deaths=[x for x in b.deaths if "彷徨" not in x["name"]])
    if detail:
        summary.update(observed_predicted=rows,
                       blocked_at_105=[e for e in r["log"] if 90<e["t"]<106 and e["event"]=="block"],
                       writes=[x for x in r["stage_events"] if x["op"]=="write"],
                       critical=[x for x in r["log"]+r["stage_events"]
                                 if x.get("id") in (19,23,44) and x.get("event")!="aim"])
    return summary


if __name__=="__main__":
    p=json.loads((HERE/"plan.json").read_text(encoding="utf8"))
    obs={t:v for t,_,*v in json.loads((HERE/"observed.json").read_text(encoding="utf8"))["observations"]}
    trials=[replay(p,obs,i) for i in range(64)]
    variants={name:replay(p,obs,0,kw,detail=True) for name,kw in {
        "cell_entry":dict(pen_radius=1),"no_fly_delay":dict(fly_delay=False),
        "old_reach":dict(reach=.2),"local_jump":dict(field_jump=False),
        "block_soldier":dict(soldier_block=True),"strict_fish":dict(wait_for_extra_fish=True)
    }.items()}
    counts=Counter(x["outcome"] for x in trials)
    best=max(trials,key=lambda x:x["end"])
    result=dict(model=sha256(Path(__file__).read_bytes()).hexdigest(),outcomes=counts,strict=trials,
                best=replay(p,obs,best["seed"],detail=True),
                seed0=replay(p,obs,0,detail=True),variants=variants,
                diagnostic=replay(p,obs,0,diagnostic=True,detail=True),
                timing=[replay(p,obs,0,hz=h) for h in (5,20,30)])
    (HERE/"revised_results.json").write_text(json.dumps(result,ensure_ascii=False,indent=1)+"\n",encoding="utf8")
    print(counts,best,[(k,x["end"]) for k,x in variants.items()])
