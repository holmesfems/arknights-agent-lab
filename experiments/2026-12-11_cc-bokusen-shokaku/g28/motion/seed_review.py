from ines_transition import f,simulate,conditional,sys,Path,dump
from archive_target import counted
from collections import Counter
def run(k,n):
    p,=[p for p in f.PANELS.values() if k in f.ev.observations(p)]
    plan=conditional(f.plan_for(p,k),k,"not_before")
    out=[]
    for seed in range(n):
        r=simulate(dict(plan,seed=seed),123,"direct-contact3")
        l=r["log"]
        kills=[(x["t"],x["id"]) for x in counted(l)]
        out.append(dict(seed=seed,errors=r["errors"],choices=r["choices"],kills=kills,
                        count=sum(t<=3613/30+1e-6 for t,i in kills),
                        cancels=[(x["t"],x["id"])for x in l if x["event"]=="cancel" and x["t"]>=116],
                        pulls=[x for x in l if x["event"]=="pull"]))
    print(k,Counter(x["count"] for x in out),Counter(tuple(x["kills"][15:18])for x in out).most_common(4),sum(bool(x["errors"]) for x in out))
    return out
if __name__=="__main__":dump(Path(sys.argv[3]),run(sys.argv[1],int(sys.argv[2])))

