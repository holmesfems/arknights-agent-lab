"""First visible dark projectile outside Wang's ring, annotated in 960x540 video."""
from viewer import f,simulate,recording,panel,Path,json,sys
from statistics import median

def audit():
    out={}
    for k,i in [(5,1399),(3,1400),(4,1404),(6,1393)]:
        film=f"G3A0{k}"
        if not (panel.OUT/film).exists():panel.recording(panel.FILM/film)
        clock={j:t for t,j,_ in recording(panel,film)}
        t=clock[i]
        row=out[film]=dict(frame=i,t=t,split="discovery" if k==5 else "repeat")
        for mode in ("rank","guard","born","arrival","wang-entry"):
            r=simulate(f.build(k),20,"direct-"+mode)
            assert not r["errors"]
            a=next(e for e in r["log"] if e["event"]=="launch" and e["name"]==f.battle.WANG)
            row[mode]=dict(t=a["t"],error_f=round(30*(a["t"]-t),3),target=a["target"])
        print(film,t,[row[m]["error_f"] for m in ("rank","born","arrival","wang-entry")])
    for mode in ("rank","born","arrival","wang-entry"):
        v=[abs(r[mode]["error_f"]) for r in out.values()]
        print(mode,median(v),max(v))
    return out

if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(audit(),indent=1),"utf8")

