"""Offline paired sensitivity trials. Never launch the client or edit live steps."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import copy
import csv
import json

from own340_sim.replay340 import build, CC, OUT, Video2, sim16
from v2_sim import fork34, BAG, ASC, INES, WANG, CLOSURE


def variant(plan, route, wang=25.4):
    a = copy.deepcopy(plan)
    e = a["events"]
    assert e[24]["name"] == CLOSURE and e[19]["name"] == WANG
    e[19]["t"] = wang
    if route == "skip":
        del e[20]
    elif route in ("before","between"):
        # Retreat uses 0.11 s of selected slow motion in own340.
        if route=="before":
            e[24]["t"] = wang
            e.insert(19,e.pop(24))
        else:
            e[20]["t"] = wang + .11
            e.insert(20,dict(e.pop(24),t=wang+.11))
    elif route != "normal":
        raise ValueError(route)
    return a


def metrics(b):
    def placed(name,t):
        return any(x["event"]=="deploy" and x["name"]==name and x["t"]<=t for x in b.log)
    deaths = [x["name"] for x in b.log if x["event"]=="death" and x["name"] in b.load]
    kills = {x["id"]:x["t"] for x in b.log if x["event"]=="kill"}
    return dict(end=round(b.t,3), error=b.errors[0]["reason"] if b.errors else "",
                deaths=deaths, ines=next((x["before"]["dp"] for x in b.actions
                         if x["action"]["t"]==32.96),None),
                flyers=all(kills.get(i,999)<50 for i in (0,1,2)),
                bag=placed(BAG,39.24) and b.t>58 and BAG not in deaths,
                wall=any(x["op"]=="wall" and x["pos"]==(3,2) and x["t"]<61 for x in b.stage.events),
                asc=placed(ASC,72.12), knife=b.t>98.67, wave=b.t>=141.39)


def paired(seed):
    p=build()
    p["model"]["medic_windup_frames"]=9
    start=sim16(p,seed,19.2,Video2)
    # Conditional budgets. The roll itself is not a draw from the pass distribution.
    cases=[(17,8,"normal",25.4),(16,6,"skip",25.4),(15,5,"skip",25.8),
           (16,6,"between",25.4),(14,4,"before",25.4)]
    result=[]
    for value,dp,route,t in cases:
        def reset(z):
            z.dp=value
        b=fork34(start,p,25.3,reset)
        def budget(z):
            z.dp=dp
        c=fork34(b,variant(p,route,t),142.89,budget)
        result.append(dict(seed=seed,value=value,dp=dp,route=route,**metrics(c)))
    return result


if __name__=="__main__":
    with ProcessPoolExecutor(4) as pool:
        rows=[r for group in pool.map(paired,range(108524,108608)) for r in group]
    with (OUT/"chil_pairs.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    for route,value in sorted(set((r["route"],r["value"]) for r in rows)):
        a=[r for r in rows if (r["route"],r["value"])==(route,value)]
        print(route,value,Counter(r["ines"] for r in a),
              {k:sum(r[k] for r in a) for k in ("flyers","bag","wall","asc","knife","wave")},
              sum(all(r[k] for k in ("flyers","bag","wall","asc","knife")) for r in a))
