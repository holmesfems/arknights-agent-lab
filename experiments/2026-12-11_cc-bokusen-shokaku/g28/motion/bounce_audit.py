"""The manually read gaps are observations only, never model inputs."""
from chain_display import FILMS,conditional,f,simulate,counted,trial,dump,Path,sys,distribution
from archive_g3 import read
from bounce_score import MODES
GAPS={"D02":1,"D03":1,"A05":1,"G01":1,"F01":2,"A04":3,"C01":2}

def link(log):
    kill=counted(log)[11]
    i=log.index(kill)
    x,h=log[i-2:i]
    out=dict(kill=kill,previous=h)
    if x["event"]!="chain_impact" or x["leg"]!=1 or h["event"]!="hit" or not x["target"]==h["target"]==kill["id"]:return out
    for y,z in zip(log[i+1:],log[i+2:]):
        if y["event"]=="chain_impact" and y["leg"]==2 and (x["id"],x["release"],x["pair"])==(y["id"],y["release"],y["target"]):
            assert z["event"]=="hit" and z["target"]==y["target"]
            out.update(second=z,gap=round(30*(y["t"]-x["t"])),match=[round(v["nominal"]) for v in (h,z)]==[3281,2983])
            break
    return out

def audit(prefix,pop):
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    out={}
    for m in MODES:
        results=out[m]={}
        for k in FILMS:
            t,i=prefix[k]["edges"]["12"]
            p=conditional(f.plan_for(paths[k],k),k,"not_before")
            r=simulate(p,110,"direct-"+m)
            if r["errors"]:raise ValueError(r["errors"])
            row=results[k]=link(r["log"])
            row.update(frame=i,observed=t,observed_gap=GAPS[k],error=round(30*(row["kill"]["t"]-t),3),
                       late=trial(p,m,pop[k]["obs"]))
        a=list(results.values())
        hits=[s for x in a for s in x["late"]["shots"]]
        print(m,[(round(x["error"],1),x.get("gap"),x.get("match")) for x in a])
        print(distribution([x["error"] for x in a]),len(hits),sum(h.get("same",False) for h in hits),
              distribution([h["error"] for h in hits if "error" in h]),distribution([x["late"]["error"] for x in a if x["late"]["error"]!=None]))
    return out

if __name__=="__main__":dump(Path(sys.argv[3]),audit(read(Path(sys.argv[1])),read(Path(sys.argv[2]))))
