"""Measured development contrasts. No holdout import."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from g25_study import *


def probe(spec):
    ds=[]
    for k,c in observations(DEV).items():
        p=load(k)
        r=run(p,spec,180,True,c)
        s=sum(abs(x[0]-f["kills"]) for (t,x),f in zip(sorted(c.items()),r["frames"]))
        ds.append([s,r["metrics"]["defense"],len(r["errors"]),r["frames"][-2]["dp"],
                   [e["t"] for e in r["log"] if e["event"]=="kill" and e["id"]<57][:8]])
    qs=[]
    for p,add in [(load("battle_results/reduced.json"),{}),
                  (load("battle_results/reduced.json"),{"cage_limit":1}),
                  (read(ROOT/"review_goal2_out/audit_batch_top_plans.json")[0],{})]:
        r=run(p,spec|add,200)
        qs.append([r["valid"],r["frames"][-1]["t"],[x["reason"] for x in r["errors"]]])
    return dict(spec=spec,dev=ds,controls=qs)


if __name__=="__main__":
    grid=[dict(ally_windup=a,windup=w,stage=dict(local_repath=g),
               enemy_deadlines=d,precise_impacts=i)
          for a,w,g,d,i in product((0,.3),(.5,.7,.9),(False,True),(False,True),(False,True))]
    with ProcessPoolExecutor(5) as pool:
        rows=list(pool.map(probe,grid))
    save("probe.json",rows)
    for v in sorted(rows,key=lambda v:sum(d[0] for d in v["dev"]))[:5]:
        print(v["spec"],[d[0] for d in v["dev"]],v["controls"])

