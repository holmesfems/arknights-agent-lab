"""Compare observed writer shots, preserving missing predictions and deaths."""
import sys,json
from pathlib import Path
sys.path.insert(0,'g28/motion')
from viewer import f,simulate
from lateprobe import trace

def audit(k,mode):
    if k==6:
        r=simulate(f.build(k),119.55,mode)
        release=contact=None
    else:
        _,r,release,contact,_=trace(k,mode)
    if r["errors"]:raise ValueError((k,r["errors"][0]))
    target=f.battle.TRAG
    log=r["log"]
    shots=[e for e in log if e["event"]=="writer" and e["target"]==target and e["t"]>=97]
    hits=[e for e in log if e["event"]=="hit" and e["target"]==target and e["t"]>=97
          and any(e["source"]==s["id"] and abs(e["t"]-s["due"])<1e-6 for s in shots)]
    predicted=target in r["frames"][-1]["units"]
    err=None
    if release and len(shots)==len(hits)==1:
        err=[round(30*(x-y),2) for x,y in ((shots[0]["t"],release),(hits[0]["t"],contact))]
    return dict(observed=[release,contact],shots=shots,hits=hits,errors_F=err,
                alive=predicted,alive_match=predicted==(k==6))

if __name__=="__main__":
    result={}
    for m in ("old","direct-rejoin","direct-rejoin-edge","direct-ink","direct-ink-edge"):
        a=result[m]={i:audit(i,m) for i in range(3,7)}
        print(m,[s["errors_F"] for s in a.values()],[s["alive"] for s in a.values()])
    Path(sys.argv[1]).write_text(json.dumps(result,indent=1,ensure_ascii=False),"utf8")

