"""Replay matched throw/slash labels, changing only the cage RNG stream."""
import sys, random, statistics, math
from pathlib import Path
sys.path.insert(0,"g28/motion")
from ines_modes import observed,conditional,f,json
from modes import configure
from counter_wave import window,counters

def run(plan,mode,seed,marks,obs):
    class Trial(f.Base):
        trace_motion=True
    b=configure(Trial,mode)(plan,False)
    b.pull_rng=random.Random("pull:"+str(seed))
    r=b.run(103,[],30)
    if r["errors"]:raise ValueError(r["errors"])
    launches=[]
    attack=None
    kills=[]
    events=[]
    for x in r["log"]:
        kind=x["event"]
        if kind=="kill" and x["id"]<len(f.battle.DATA["spawns"]):
            kills.append(x)
        if kind in ("pull","first_bind","block","cancel"):
            events.append(x)
        if x.get("name")!=f.battle.INES:continue
        if kind=="attack":attack=x
        if kind=="launch":
            if attack is None:raise ValueError(x)
            launches.append(dict(t=x["t"],kind=attack.get("anim"),target=x["target"]))
            attack=None
    pairs=[]
    for mark in marks:
        match=min(launches,key=lambda e:abs(e["t"]-mark["t"]),default=None)
        if not match or abs(match["t"]-mark["t"])>=.5:
            pairs.append(None)
            continue
        launches.remove(match)
        pairs.append(dict(**match,error=round(30*(match["t"]-mark["t"]),3),same=match["kind"]==mark["kind"]))
    return dict(pairs=pairs,events=events,kills=kills[9:11],
                errors=[round(30*(kills[n-1]["t"]-obs["events"][n]["first"][0]),3)
                        if len(kills)>=n else None for n in (10,11) if n in obs["events"]])

def report(data):
    for mode in next(iter(data.values()))["modes"]:
        for seed in (0,None):
            rows=[r for case in data.values() for j,r in enumerate(case["modes"][mode]) if seed in (None,j)]
            def score(xs):
                xs=sorted(abs(x) for x in xs if x is not None)
                return (len(xs),round(statistics.median(xs),2),xs[math.ceil(.9*len(xs))-1]) if xs else ()
            print(mode,seed,len(rows),[score(r["errors"][j] for r in rows if len(r["errors"])>j) for j in (0,1)],
                  [(sum(bool(x and x["same"]) for x in col),score(x["error"] for x in col if x))
                   for col in zip(*(r["pairs"] for r in rows))],flush=True)

if __name__=="__main__":
    labels=json.loads(Path(__file__).with_name("ines_modes.json").read_text("utf8"))["labels"]
    groups={k:g for g,p in f.PANELS.items() for k in f.ev.observations(p)}
    obs=counters({k:window(k) for k in labels})
    out={}
    for k,frames in labels.items():
        plan=conditional(f.plan_for(f.PANELS[groups[k]],k),k,"not_before")
        marks=observed(k,frames)
        row=out[k]=dict(group=groups[k],marks=marks,hud=obs[k],modes={})
        for mode in sys.argv[3:]:
            row["modes"][mode]=[run(plan,mode,i,marks,obs[k]) for i in range(int(sys.argv[2]))]
    Path(sys.argv[1]).write_text(json.dumps(out,ensure_ascii=False),"utf8")
    report(out)

