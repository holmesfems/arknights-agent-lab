"""Compare early stamp signals, Ines S2 payments and stamp victims."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import f,Path,json,conditional,np
from viewer import simulate

def stats(errors):
    return np.percentile(np.abs(errors),[50,90]).round(3).tolist() if errors else None

def audit(phase,opening,second,mode):
    out={}
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    for k,v in phase.items():
        p=f.build(int(k[-1])) if k.startswith("G3A") else conditional(f.plan_for(paths[k],k),k,"not_before")
        r=simulate(p,63,mode)
        if r["errors"]:raise ValueError(r["errors"])
        l=r["log"]
        stamps=[e for e in l if e["event"]=="hit" and e["source"]=="印字" and isinstance(e["target"],int)]
        waves=sorted({e["t"] for e in stamps})
        if len(waves)!=2:raise ValueError("missing stamp")
        row=out[k]=dict(victims=[[e["target"] for e in stamps if e["t"]==t]for t in waves])
        row["delta"]=[30*(t-v[a]["signal"][0]) for a,t in zip(("trago","to59"),waves) if a in v]
        row["first_kill"]=next(e for e in l if e["event"]=="kill")
        if k in opening and k in second:
            dp=[e["t"] for e in l if e["event"]=="attack_dp" and e["name"]==f.battle.INES]
            row["observed"]=[x[k]["obs"]["count"] for x in (opening,second)]
            row["predicted"]=[sum(t<26 for t in dp),sum(t>=26 for t in dp)]
            row["paid"]=dp
            if row["predicted"][1]==row["observed"][1]:
                row["second_errors"]=[30*(t-x[0]) for t,x in zip([t for t in dp if t>=26],second[k]["obs"]["gains"])]
    print(mode,stats([x for v in out.values() for x in v["delta"]]),
          [v["predicted"]for v in out.values() if "paid" in v],
          stats([x for v in out.values() for x in v.get("second_errors",[])]))
    return out

if __name__=="__main__":
    args=[json.loads(Path(p).read_text("utf8")) for p in sys.argv[1:4]]
    result={m:audit(*args,m) for m in sys.argv[5:]}
    Path(sys.argv[4]).write_text(json.dumps(result,ensure_ascii=False,indent=1),"utf8")

