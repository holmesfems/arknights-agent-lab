"""Alternative timing and transfer model. Terminal wins stop the action queue."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import hashlib
from math import dist
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from revised import Revised, MANTRA, HERE, TILES
from engine import DATA


class Flight(Revised):
    lag=.45
    scope="air"
    coin_timing=True
    allow_near=True

    def __init__(self,p,diagnostic=False):
        super().__init__(p,diagnostic)
        self.queue=[]
        if self.coin_timing:
            self.cfg.update(coin_windup=.8,coin_projectile=.6)

    def spawn(self,i,key,route,*,wave=False):
        if wave and (self.scope=="all" or
                     TILES[tuple(DATA["routes"][route]["start"])]["tileKey"]=="tile_flystart"):
            count=max(0,1+int((self.t-self.stage.cfg["stamp_first"])//self.stage.cfg["period"]))
            self.queue.append((self.t+self.lag*count,i,key,route))
        else:
            super().spawn(i,key,route,wave=wave)

    def engagement(self):
        while self.queue and self.queue[0][0]<=self.t+1e-8:
            _,i,key,route=self.queue.pop(0)
            super().spawn(i,key,route,wave=True)
        super().engagement()

    def hostile(self,e):
        interval=e["interval"]
        if self.coin_timing and e["coins"]:
            e["interval"]=2
        super().hostile(e)
        e["interval"]=interval

    def jump(self,e,m):
        if not self.allow_near:
            return super().jump(e,m)
        if self.t<e.get("jump_at",0) or not e.get("jumps"):
            return
        candidates=[o for o in self.visible() if o is not e and
                    (self.affected(o,m) or dist(o["pos"],e["pos"])<=2+self.cfg["reach"])]
        if not candidates:
            return
        other=min(candidates,key=lambda o:dist(o["pos"],e["pos"]))
        e["jumps"]-=1
        e["jump_at"]=self.t+m["p"]["chain_interval"]
        for target in (e,other):
            self.hit(MANTRA,target,m["atk"]*m["p"]["chain"],"element")


def inputs():
    return json.loads((HERE/"plan.json").read_text(encoding="utf8"))


def verify(i,options=None,hz=10,detail=False):
    p=dict(inputs(),seed=i)
    model=type("Scenario",(Flight,),options or {})
    b=model(p)
    obs={t:v for t,_,*v in json.loads((HERE/"observed.json").read_text(encoding="utf8"))["observations"]}
    r=b.run(330,obs,hz)
    summary=dict(seed=i,hz=hz,strict=r["outcome"],prefix=r["outcome"],kills=b.kills,
                 end=b.t,finish=b.finish,life=b.life,first_leak=b.leaks[:1],errors=b.errors)
    if b.finish is not None:
        # Verify an actual prefix in a fresh strict simulation. Never supply
        # future actions, a target score, a forced death or a finish timestamp.
        prefix=[a for a in p["events"] if a["t"]<=b.finish]
        p2=dict(p,events=prefix)
        copy=model(p2)
        second=copy.run(330,obs,hz)
        assert second["complete"] and second["valid"] and second["outcome"]=="VICTORY"
        assert copy.finish==b.finish and copy.life==1 and copy.kills==len(DATA["spawns"])
        assert copy.log==b.log and not second["errors"]
        summary.update(prefix=second["outcome"],executed=len(prefix),skipped=len(p["events"])-len(prefix),
                       remaining=Counter(e["name"] for e in b.enemies.values()))
    if detail:
        frames={x["t"]:x for x in r["frames"] if x["t"]<=(b.finish or b.t)}
        summary.update(compare=[[t,v,[frames[t][k] for k in ("kills","dp","slots")]]
                                for t,v in obs.items() if t in frames],
                       timing=[x for x in r["log"] if x.get("id") in (19,23,44,54,55) and
                               x["event"] in ("spawn","kill","coin","coin_miss","aim","block")],
                       deaths=[x for x in b.deaths if "檻" not in x["name"]])
    return summary


def summarize(rows):
    wins=[x for x in rows if x["prefix"]=="VICTORY"]
    return dict(n=len(rows),strict=Counter(x["strict"] for x in rows),
                prefix=Counter(x["prefix"] for x in rows),
                skipped=Counter(x["skipped"] for x in wins),
                finish=[x["finish"] for x in wins],seeds=[x["seed"] for x in wins])


if __name__=="__main__":
    with ProcessPoolExecutor(max_workers=5) as pool:
        groups={}
        experiments=[("development",range(64),{}),("replication",range(1000,1128),{}),
                     ("all_gates",range(16),{"scope":"all"}),
                     ("no_lag",range(16),{"lag":0}),
                     ("old_coins",range(16),{"coin_timing":False}),
                     ("field_only",range(16),{"allow_near":False}),
                     ("require_fish",range(16),{"wait_for_extra_fish":True})]
        for name,seeds,options in experiments:
            rows=list(pool.map(verify,seeds,[options]*len(seeds)))
            groups[name]=dict(summary=summarize(rows),options=options,trials=rows)
            print(name,groups[name]["summary"],flush=True)
    evidence=[verify(i,hz=h,detail=True) for i in (0,14) for h in (5,10,20,30)]
    files=[HERE/f for f in ("plan.json","observed.json","engine.py","revised.py","flight.py")]
    report=dict(sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
                groups=groups,evidence=evidence)
    (HERE/"flight_results.json").write_text(json.dumps(report,ensure_ascii=False,indent=1)+"\n",encoding="utf8")
