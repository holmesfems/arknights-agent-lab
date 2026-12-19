"""Vary one RNG independently. Do not select seeds from observations."""
from chain_display import FILMS,f,conditional,Path,sys,dump
from viewer import panel
from archive_g3 import read
from collections import Counter
import random,json
from modes import configure
from archive_target import counted
from chain_display import impacts

def measure(k,obs,plan,mode,count,variable="retain"):
    if variable not in ("retain","pull"):raise ValueError(variable)
    rows=[json.loads(s) for s in (panel.FILM/k/"index.jsonl").read_text("utf-8-sig").splitlines()]
    ref=next(x for x in rows if x["id"]=="trago_again")
    signals=[x for x in obs["marks"] if x["t"]>=106.1]
    result=dict(variable=variable,prior=ref["enemies"][0],expected=[x["label"] for x in signals],draws=[])
    c=configure(type("Test",(f.Base,),dict(trace_motion=True)),"direct-"+mode)
    for seed in range(count):
        b=c(plan,False)
        if variable=="retain":b.rng=random.Random(seed)
        else:b.pull_rng=random.Random("pull:"+str(seed))
        r=b.run(110,[],30)
        if r["errors"]:
            result["draws"].append(dict(seed=seed,error=r["errors"][0]))
            continue
        log=r["log"]
        kills=counted(log)
        shots=impacts(log,106.1,109.5)
        values=[round(x["nominal"]) for x in shots]
        prior=sum(x["t"]<ref["game_t"] for x in kills)
        actors={x["id"] for x in shots}
        markers=[x for x in log if x["t"]>=99 and x.get("id") in actors and
                 x["event"] in ("cancel","burst","paralyze","chain_primary","chain_release","block")]
        result["draws"].append(dict(seed=seed,prior=prior,values=values,shots=shots,markers=markers,
            error_f=round(30*(kills[14]["t"]-obs["kill"][0]),3) if len(kills)>=15 else None))
    return result

if __name__=="__main__":
    data=read(Path(sys.argv[1]))
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    out={}
    for k in FILMS:
        plan=conditional(f.plan_for(paths[k],k),k,"not_before")
        row=out[k]=measure(k,data[k]["obs"],plan,sys.argv[3],int(sys.argv[4]),*sys.argv[5:])
        print(k,row["prior"],row["expected"],Counter((x.get("prior"),tuple(x.get("values",[]))) for x in row["draws"]),flush=True)
    dump(Path(sys.argv[2]),out)
