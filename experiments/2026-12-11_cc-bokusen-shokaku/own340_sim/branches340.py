"""Resample only post-200s combat after conditioning on the observed lane and #29."""
import json
from own340_sim.replay340 import OUT, Passed29, aligned_plan, sim16
from v2_sim import fork34
from own340_sim.screen340 import CHECKS

def search():
    p=aligned_plan()
    b=sim16(p,108602,200,Passed29)
    runs=[]
    for seed in range(108524,108608):
        c=fork34(b,p,360,lambda model:model.rng.seed(seed))
        runs.append(dict(seed=seed,t=c.t,leak=c.leaks[:1],errors=c.errors[:1],
            kills=[sum(x["event"]=="kill" and x["id"]<57 and x["t"]<=t for x in c.log)
                   if t<=c.t else None for t in CHECKS],
            dp=next((x["after"]["dp"] for x in c.actions if x["action"]["t"]==238.2),None),
            deaths=[(x["t"],x["name"]) for x in c.log if x["event"]=="death" and x["name"] in c.load]))
    (OUT/"branches.json").write_text(json.dumps(runs,ensure_ascii=False,indent=1),encoding="utf8")
    print(sum(x["t"]>=238.64 for x in runs),max(runs,key=lambda x:x["t"]))


def anchored():
    p=aligned_plan()
    b=sim16(p,108602,200,Passed29)
    c=fork34(b,p,238.6,lambda z:z.rng.seed(108544))
    results=[]
    for bonus,cast,retreat in [(False,247.5,248.3),(True,247.5,248.3),
                               (True,247.5,248.1),(True,247.8,248.1)]:
        def change(z):
            z.dp=16
            if bonus:
                z.stock_sp.add("テキサス")
        events=[dict(a,t={247.5:cast,248.3:retreat}.get(a["t"],a["t"])) for a in p["events"]]
        d=fork34(c,dict(p,events=events),258.5,change)
        occupied=(8,3) in d.stones
        if occupied:
            events=[a for a in events if a["t"]!=258.6]
        if not d.errors and not d.leaks:
            d=fork34(d,dict(p,events=events),360)
        results.append(dict(stock=bonus,cast=cast,retreat=retreat,occupied=occupied,end=d.t,
            errors=d.errors,leaks=d.leaks,
            actions=[x for x in d.actions if x["action"]["t"]>=238.64],
            events=[x for x in d.log if x["t"]>=246 and x["event"] in
                    ("death","wait","skip","skill","coin","coin_miss","income")]))
    (OUT/"anchored.json").write_text(json.dumps(results,ensure_ascii=False,indent=1),encoding="utf8")


def reference_tiles():
    p=aligned_plan()
    b=sim16(p,108602,200,Passed29)
    results=[]
    for seed in (108544,108565):
        c=fork34(b,p,238.6,lambda z:z.rng.seed(seed))
        def change(z):
            z.dp=dp
            z.stock_sp.add("テキサス")  # conditional READY, reference video 504s
        for tile,dp in (([3,0],16),([4,0],16),(None,16),([3,0],17),([3,0],18)):
            events=[]
            for a in p["events"]:
                if a["t"]==258.6 and not tile:
                    continue
                if a["t"]==251.9:
                    a=dict(a,pos=[4,1])
                if a["t"]==258.6:
                    a=dict(a,pos=tile)
                events.append(dict(a,t={247.5:247.8,248.3:248.1}.get(a["t"],a["t"])))
            d=fork34(c,dict(p,events=events),360,change)
            results.append(dict(seed=seed,dp=dp,stone=tile,t=d.t,errors=d.errors,leaks=d.leaks,
                actions=[x for x in d.actions if x["action"]["t"]>=238.64],
                events=[x for x in d.log if x["t"]>=246 and x["event"] in
                        ("death","wait","skill","coin","coin_miss","income")]))
    (OUT/"tiles.json").write_text(json.dumps(results,ensure_ascii=False,indent=1),encoding="utf8")


if __name__=="__main__":
    search()
    anchored()
    reference_tiles()
