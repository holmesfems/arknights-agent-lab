"""Compare observed opening swings with scheduled, released and landed attacks."""
from pathlib import Path
import sys,csv
sys.path.insert(0,"g28/motion")
from archive_g3 import read,dump,ROOT
from archive_target import change,counted,contacts,cv,f
from archive_scores import distribution
from viewer import simulate

MODES=("direct-tile","direct-imprint-tile","direct-tile-nerve","direct-imprint-nerve","direct-imprint-radius","direct-local-expose")

def observe(k,marks):
    swings=[m for m in marks if m["t"]<21]
    last=swings[-1]
    start=last["frame"]-14
    cap=cv.VideoCapture(str(ROOT/k/"battle.mp4"))
    rows=[]
    try:
        cap.set(1,start)
        for i in range(start,start+27):
            ok,img=cap.read()
            if not ok:raise ValueError(k)
            rows.append((None,i,img[25:50,679:710].copy(),None))
    finally:cap.release()
    edge=change(rows)
    if edge is None:raise ValueError((k,"no counter edge"))
    gap=last["frame"]-edge[1]
    with (ROOT/k/"battle.frames.csv").open(encoding="utf-8-sig") as fh:
        wall=[float(r["elapsed_sec"]) for r in csv.DictReader(fh)]
    dt=wall[last["frame"]]-wall[edge[1]]
    return dict(swings=swings,edge=edge[1],gap=gap,elapsed=dt,estimate=last["t"]-dt)

def zones(log):
    trials=[dict(start=x["t"],target=x["targets"][0]) for x in log
            if x["event"]=="attack" and x.get("name")==f.battle.TRAG and 38.9<x["t"]<43.5]
    out=[]
    for x in contacts(log,trials):
        if not x:
            out.append(None)
            continue
        a,b=x["position"][:2]
        out.append("upper" if abs(b)<.5 else "near" if abs(a-3)<1 and .5<=b<2 else "other")
    return out

def measure(log,obs):
    kills=counted(log)
    shots=[e for e in log if e["t"]<21 and e.get("name")=="イネス" and e["t"]>=12]
    starts=[e["launch"] for e in shots if e["event"]=="attack"]
    releases=[e["t"] for e in shots if e["event"]=="launch"]
    hits=[e["t"] for e in shots if e["event"]=="impact"]
    fails=[e for e in shots if e["event"] in ("launch_failed","miss")]
    return dict(starts=starts,releases=releases,impacts=hits,fails=fails,zones=zones(log),
                first=kills[0]["t"],third=kills[2]["t"],
                delta=[round((a-b["t"])*30,3) for a,b in zip(starts,obs["swings"])])

def audit(data,visual,targets):
    results={}
    for k,v in visual.items():
        obs=observe(k,v["marks"])
        models={}
        for m in MODES:
            r=simulate(data[k]["plan"],44,m)
            if r["errors"]:raise ValueError(r["errors"])
            models[m]=measure(r["log"],obs)
        actual=[next(iter(z)) if len(z)==1 else None for z in targets[k]["contacts"]]
        results[k]=dict(obs=obs,third=targets[k]["third"][0],actual=actual,models=models)
    return results

def summary(results):
    for m in MODES:
        xs=[r["models"][m] for r in results.values()]
        print(m,sum(bool(a) and a==b for r in results.values() for a,b in zip(r["actual"],r["models"][m]["zones"])),
              {k:sum(len(x[k]) for x in xs) for k in ("starts","releases","impacts","fails")},
              distribution([d for x in xs for d in x["delta"]]),
              distribution([30*(r["models"][m]["first"]-r["obs"]["estimate"]) for r in results.values()]),
              distribution([30*(r["models"][m]["third"]-r["third"]) for r in results.values()]))
    print({k:v["obs"]["gap"] for k,v in results.items()})

if __name__=="__main__":
    rows=audit(*(read(Path(p)) for p in sys.argv[1:4]))
    dump(Path(sys.argv[4]),rows)
    summary(rows)

