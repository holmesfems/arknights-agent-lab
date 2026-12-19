"""Calibrate geometry using the observed upper-lane cluster, not plan scores."""
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from g25_study import run,load,save,avg
from math import dist


def compare(spec):
    results={}
    for name in ("water8","D02"):
        p=load(name)
        targets={100:(7,1),107:(7,2.4),115:(5.5,3)}
        r=run(p,spec,120,True,targets)
        loss=[]
        for f in r["frames"][:-1]:
            pos=[e["pos"] for e in f["enemies"].values() if e["name"]=="挟潮・来"]
            loss.append(avg(dist(q,targets[f["t"]]) for q in pos) if len(pos)==3 else 3)
        results[name]=dict(loss=loss,wall=any(e["op"]=="wall" and e["pos"]==(6,0) for e in r["stage_events"]),
                           errors=len(r["errors"]))
    return dict(spec=spec,results=results,score=avg(x for v in results.values() for x in v["loss"]))


if __name__=="__main__":
    grid=[dict(stage={"local_repath":True},windup=.5,gate_delay=g,trap_radius=t,stone_delay=s)
          for g,t,s in product((.25,.3,.4),(.35,.45,.5,.6,.7,.8),(1.15,1.25,1.35))]
    with ProcessPoolExecutor(5) as pool:
        rows=sorted(pool.map(compare,grid),key=lambda x:x["score"])
    save("position.json",rows)
    print(rows[:2])

