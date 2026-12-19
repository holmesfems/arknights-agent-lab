"""Compare HUD readings strictly before the first infeasible input or terminal state."""
import sys,json
from pathlib import Path
sys.path.insert(0,"g28/ranged")
import flight_study as f
from modes import configure

def run(p,obs,mode):
    class Trial(f.Base):pass
    configure(Trial,mode)
    b=Trial(p,False)
    r=b.run(max(max(obs),p["events"][-1]["t"]),sorted(obs),30)
    return {a["t"]:[a["kills"],a["dp"],a["slots"]] for a in r["frames"] if a["t"] in obs and a["t"]<b.t}
def audit(candidate):
    result={}
    for group,path in f.PANELS.items():
        rows=result[group]={}
        for k,obs in f.ev.observations(path).items():
            p=f.plan_for(path,k)
            old,new=(run(p,obs,m) for m in ("old",candidate))
            paired=sorted(set(old)&set(new))
            rows[k]=dict(samples=[[t,obs[t],old[t],new[t]] for t in paired],old_n=len(old),new_n=len(new))
        print(group,summary(rows),flush=True)
    print("total",summary({(g,k):v for g,r in result.items() for k,v in r.items()}))
    return result

def summary(rows):
    points=[s for v in rows.values() for s in v["samples"]]
    def metric(i,j):
        vals=[abs(s[i][j]-s[1][j]) for s in points if s[1][j] is not None]
        return (len(vals),sum(vals))
    return [metric(i,j) for i in (2,3) for j in (0,1)]
if __name__=="__main__":
    Path(sys.argv[2]).write_text(json.dumps(audit(sys.argv[1]),ensure_ascii=False,separators=(",",":")),"utf8")
