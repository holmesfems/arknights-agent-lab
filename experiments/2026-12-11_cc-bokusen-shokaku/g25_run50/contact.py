"""Run 50 contact hypothesis. No replay state or timestamps in the battle model."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from math import dist
from statistics import mean
import sys
import hashlib
import json

sys.path.insert(0,str(Path(__file__).resolve().parent))
from flight import Flight, MANTRA, HERE, inputs, summarize
from engine import DATA


class Contact(Flight):
    suppress_touch=True
    hold_at_gate=True
    pad=.4
    winddown=1.2
    jump_window=.05

    def __init__(self,p,diagnostic=False):
        super().__init__(p,diagnostic)
        # Stage._print only uses its ally list to decide which connected
        # components are suppressed. This does not add units to the battle.
        original=self.stage._print

        def apply(t,es,allies,effects):
            extra=[]
            if self.suppress_touch:
                extra=[dict(pos=pos) for e in es if e["name"]=="抜山" and not e["hidden"]
                       for pos in self.stage.glyphs if self.overlaps(e,{pos})]
            original(t,es,list(allies)+extra,effects)
        self.stage._print=apply

    def spawn(self,i,key,route,*,wave=False):
        super().spawn(i,key,route,wave=wave)
        if self.hold_at_gate and i in self.enemies and self.enemies[i]["coins"]:
            self.enemies[i]["_wait"]=self.enemies[i]["interval"]

    def hostile(self,e):
        old=self.cfg["coin_radius"]
        self.cfg["coin_radius"]+=self.pad
        coin=e["coins"]
        try:
            super().hostile(e)
        finally:
            self.cfg["coin_radius"]=old
        if e["coins"]<coin:
            e["stop"]=self.t+self.winddown

    def jump(self,e,m):
        if self.t<e.get("jump_at",0) or not e.get("jumps"):
            return
        candidates=[o for o in self.visible() if o is not e and
                    (self.affected(o,m) or dist(o["pos"],e["pos"])<=2+self.cfg["reach"])]
        if not candidates:
            return
        # Prefer another target if multiple transfers resolve in the same frame.
        other=min(candidates,key=lambda o:(o.get("mark_time",-1)>self.t-self.jump_window,
                                           dist(o["pos"],e["pos"])))
        other["mark_time"]=self.t
        e["jumps"]-=1
        e["jump_at"]=self.t+m["p"]["chain_interval"]
        for target in (e,other):
            self.hit(MANTRA,target,m["atk"]*m["p"]["chain"],"element")


def assess(seed,options=None,hz=10,detail=False):
    p=dict(inputs(),seed=seed)
    model=type("Trial",(Contact,),options or {})
    obs={t:v for t,_,*v in json.loads((HERE/"observed.json").read_text(encoding="utf8"))["observations"]}
    b=model(p)
    snapshots=[220,260,260.3,262.68,266.45,269.6,273.23,282.61,286.99,294.52,
               298.22,300,304.36,305,306,307,308,309,310.3]
    r=b.run(330,list(obs)+snapshots if detail else [],hz)
    summary=dict(seed=seed,hz=hz,strict=r["outcome"],prefix=r["outcome"],kills=b.kills,
                 end=b.t,finish=b.finish,life=b.life,first_leak=b.leaks[:1],errors=b.errors)
    if b.finish is not None:
        prefix=[a for a in p["events"] if a["t"]<=b.finish]
        copy=model(dict(p,events=prefix))
        second=copy.run(330,[],hz)
        assert second["complete"] and second["valid"] and second["outcome"]=="VICTORY"
        assert copy.finish==b.finish and copy.life==1 and copy.kills==len(DATA["spawns"])
        assert copy.log==b.log and not second["errors"]
        summary.update(prefix=second["outcome"],executed=len(prefix),skipped=len(p["events"])-len(prefix),
                       remaining=Counter(e["name"] for e in b.enemies.values()))
    if detail:
        frames={x["t"]:x for x in r["frames"] if x["t"]<=(b.finish or b.t)}
        rows=[[t,v,[frames[t][k] for k in ("kills","dp","slots")]] for t,v in obs.items() if t in frames]
        summary.update(compare=rows,mae=[round(mean(abs(x[k]-y[k]) for _,x,y in rows),3) for k in range(3)],
                       checkpoints=[dict(t=t,dp=frames[t]["dp"],kills=frames[t]["kills"],
                                         enemies={i:e for i,e in frames[t]["enemies"].items()
                                                  if e["name"] in ("抜山","餉事","旺財")})
                                    for t in snapshots if t in frames],
                       prints=[x for x in r["stage_events"] if x["op"]=="print"],
                       timing=[x for x in r["log"] if (x.get("event")=="kill" and x["id"]<len(DATA["spawns"]))
                               or (x.get("id") in (19,23,44,54,55) and
                               x["event"] in ("spawn","coin","coin_miss","aim","block"))
                               or x["event"]=="income" or x.get("name")=="餉事"],
                       deaths=[x for x in b.deaths if "檻" not in x["name"]])
    return summary


if __name__=="__main__":
    groups={}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for name,seeds in [("development",range(64)),("replication",range(2000,2256)),
                           ("require_fish",range(2000,2256))]:
            opts=dict(wait_for_extra_fish=True) if name=="require_fish" else {}
            rows=list(pool.map(assess,seeds,[opts]*len(seeds)))
            groups[name]=dict(summary=summarize(rows),trials=rows)
            s=groups[name]["summary"]
            print(name,s["strict"],s["prefix"],s["skipped"],flush=True)
    variants={name:assess(16,kw,detail=True) for name,kw in {
        "only_center":dict(suppress_touch=False),"no_hold":dict(hold_at_gate=False),
        "no_padding":dict(pad=0),"no_winddown":dict(winddown=0),
        "nearest":dict(jump_window=0),"all_gates":dict(scope="all"),
        "require_fish":dict(wait_for_extra_fish=True)}.items()}
    evidence=[assess(16,hz=h,detail=True) for h in (5,10,20,30)]
    files=[HERE/f for f in ("plan.json","observed.json","engine.py","revised.py","flight.py","contact.py")]
    report=dict(sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
                groups=groups,evidence=evidence,variants=variants)
    (HERE/"contact_results.json").write_text(json.dumps(report,ensure_ascii=False,indent=1)+"\n",encoding="utf8")
