"""Audit-compatible random draw plus targeted changes. Strict, common horizon."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from collections import Counter, defaultdict
from statistics import pstdev
import random
import json
import time

from battle import DIRECTIONS,TILES,load
from g25_study import run,avg,save,read,ROOT

HORIZON=175
CASES={"nominal":{}, "short_hit":{"delay":.3}, "late_hit":{"delay":.7},
       "move":{"gate_delay":.4}, "windup":{"windup":.7},
       "fuse":{"stone_delay":1.35}, "layer":{"stone_layers":1},
       "one_cage":{"cage_limit":1},"capture":{"cage_radius":.7},
       "fish":{"stage":{"fish_contention":"reserve","cage_seals":False}},
       "ridge":{"stage":{"wall_hits":1}}, "hz30":{"hz":30}}


def candidates():
    rng=random.Random(20261213)
    base=load("battle_results/reduced.json")
    tiles=list(map(list,TILES))
    def mutate(p):
        q=deepcopy(p)
        ev=q["events"]
        kind=rng.choice(["facing","time","pos","drop","facing2"])
        i=rng.choice(range(len(ev)))
        e=ev[i]
        if kind.startswith("facing") and e["op"]=="deploy":
            e["facing"]=rng.choice(DIRECTIONS)
        elif kind=="time":
            e["t"]=round(max(0,e["t"]+rng.uniform(-5,5)),2)
        elif kind=="pos" and e["op"]=="deploy":
            e["pos"]=rng.choice(tiles)
        elif kind=="drop":
            ev.pop(i)
        ev.sort(key=lambda a:a["t"])
        return q,kind+"@"+str(i)
    yield "base",base
    for k in range(800):
        p,label=mutate(base)
        if rng.random()<.5:
            p,extra=mutate(p)
            label+="+"+extra
        yield f"{k}.{label}",p
    for kind in ("deploy","retreat","skill"):
        for i,e in enumerate(base["events"]):
            if e["op"]!=kind:
                continue
            for shift in (-1,1):
                p=deepcopy(base)
                p["events"][i]["t"]=round(max(0,e["t"]+shift),2)
                p["events"].sort(key=lambda a:a["t"])
                yield f"{kind}@{i}{shift:+}",p


def trial(job):
    i,p,key=job
    r=run(p,CASES[key],HORIZON)
    m=r["metrics"]
    return i,key,dict(valid=r["valid"],outcome=r["outcome"],
                      reason=r["errors"][0]["reason"] if r["errors"] else None,
                      through=r["frames"][-1]["t"] if r["frames"] else None,
                      defense=m and m["defense"],kills=m and m["kills"],
                      cause=m and m["cause"],censored=m and m["censored"])


def rank(variants,selected):
    # Tie-aware midrank on valid trials only. No fabricated score for invalid plans.
    for key in CASES:
        values=[variants[i][key]["defense"] for i in selected if variants[i][key]["valid"]]
        for i in selected:
            v=variants[i][key]
            if v["valid"]:
                v["rank"]=sum(t>v["defense"] for t in values)+(1+values.count(v["defense"]))/2
    stats=[]
    for i in selected:
        row=variants[i]
        good=[v for v in row.values() if v["valid"]]
        scores=[v["defense"] for v in good]
        ranks=[v["rank"] for v in good]
        stats.append(dict(i=i,rate=len(good)/len(CASES),n=len(good),mean=avg(scores),
                          worst=min(scores),best=max(scores),sd=pstdev(scores),
                          rank_min=min(ranks),rank_max=max(ranks),rank_sd=pstdev(ranks),
                          failures=[k for k,v in row.items() if not v["valid"]],
                          censored=sum(v["censored"] for v in good)))
    return sorted(stats,key=lambda v:(-v["rate"],-v["worst"],-v["mean"],v["sd"]))


def main():
    start=time.perf_counter()
    plans=[]
    groups=defaultdict(list)
    lookup={}
    draw=[]
    for label,p in candidates():
        key=json.dumps(p,sort_keys=True)
        if key not in lookup:
            lookup[key]=len(plans)
            plans.append(p)
        i=lookup[key]
        groups[i].append(label)
        draw.append(i)
    outcomes=defaultdict(dict)
    with ProcessPoolExecutor(5) as pool:
        for i,key,result in pool.map(trial,((i,p,"nominal") for i,p in enumerate(plans)),chunksize=3):
            outcomes[i][key]=result
        valid=[i for i in outcomes if outcomes[i]["nominal"]["valid"]]
        best=sorted(valid,key=lambda i:(-outcomes[i]["nominal"]["defense"],-outcomes[i]["nominal"]["kills"]))
        # Keep a comparison group across the whole valid range.
        selected=list(dict.fromkeys(best[:60]+best[::max(1,len(best)//12)]+([0] if 0 in valid else [])))
        for i,key,result in pool.map(trial,((i,plans[i],key) for i in selected for key in CASES if key!="nominal"),chunksize=2):
            outcomes[i][key]=result
    stats=rank(outcomes,selected)
    batch=[outcomes[i]["nominal"] for i in draw[1:801]]
    summary=dict(draws=800,unique=len(set(draw[1:801])),unchanged=draw[1:801].count(0),
                 valid=sum(v["valid"] for v in batch), distinct_total=len(plans),distinct_valid=len(valid),
                 failures=Counter(v["reason"] or v["outcome"] for v in batch if not v["valid"]),
                 outcomes=Counter(v["outcome"] for v in batch if v["valid"]),base=outcomes[0]["nominal"],
                 top=best[:60], ensemble=len(selected),
                 lost_top60={key:sum(not outcomes[i][key]["valid"] for i in best[:60]) for key in CASES},
                 best=outcomes[best[0]]["nominal"] if best else None,
                 seconds=time.perf_counter()-start)
    save("search.json",dict(summary=summary,stats=stats,cases=CASES,groups=groups,outcomes=outcomes))
    save("search_plans.json",plans)
    print(summary,stats[:1])


if __name__=="__main__":
    main()

