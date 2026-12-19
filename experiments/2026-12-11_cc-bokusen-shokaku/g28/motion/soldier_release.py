"""Compare pre-release states on D02, without changing any action."""
import sys,time,statistics,json
from pathlib import Path
sys.path.insert(0,"g28/motion")
from counter_wave import f,conditional
from modes import configure

def run(modes,repeat=6):
    p=conditional(f.plan_for(f.PANELS["development"],"D02"),"D02","not_before")
    action=next(a for a in p["events"] if a.get("value")=="ReleaseCage" and tuple(a["pos"])==(6,3))
    t=round((round(30*action["t"])-2)/30,7)
    classes={m:configure(type("Trial",(f.Base,),{}),m) for m in modes}
    out={m:dict(seconds=[]) for m in classes}
    for i in range(repeat+1):
        j=i%len(modes)
        for m in modes[j:]+modes[:j]:
            start=time.perf_counter()
            b=classes[m](p,False)
            r=b.run(t,[],30)
            elapsed=time.perf_counter()-start
            if r["errors"]:raise ValueError(r["errors"])
            if i:out[m]["seconds"].append(elapsed)
            cage=b.units.get(b.cage_name(tuple(action["pos"])))
            state=dict(hp=cage["hp"],block=cage["p"]["block"],caught=sorted(cage["caught"])) if cage else None
            if i and state!=out[m]["state"]:raise ValueError("non-deterministic")
            out[m].update(state=state,t=t)
    for m in modes:
        out[m]["median_ms"]=round(1000*statistics.median(out[m]["seconds"]),2)
        out[m]["errors"]=classes[m](p,False).run(action["t"]+.2,[],30)["errors"]
    return out

if __name__=="__main__":
    report=run(sys.argv[2:])
    Path(sys.argv[1]).write_text(json.dumps(report,ensure_ascii=False,indent=1),"utf8")
    for m,v in report.items():print(m,v["t"],v["state"],v["median_ms"],len(v["errors"]))

