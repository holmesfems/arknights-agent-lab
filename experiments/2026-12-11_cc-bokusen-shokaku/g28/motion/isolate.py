"""Paired diagnostic interventions on the physics model only."""
import sys,json
from pathlib import Path
sys.path.insert(0,"g28/ranged")
import flight_study as f
from modes import configure

def trial(plan,obs,mode):
    class Probe(f.Base):
        trace_motion=True
        def motion_speed(self,u):
            if mode=="writer-only":return 0
            return super().motion_speed(u)
        def hostile(self,e):
            if mode!="ally-only":return super().hostile(e)
            self.apk_motion=False
            try:super().hostile(e)
            finally:self.apk_motion=True
    configure(Probe,"new" if mode=="writer-only" else "release" if mode=="ally-only" else mode)
    b=Probe(plan,True)
    r=b.run(max(max(obs),180),sorted(obs),30)
    seq=[]
    for e in r["log"]:
        key=e["event"]
        if key in ("writer","aim","aim_cancel","death","capture","burst","miss","cancel","paralyze") or (key=="hit" and isinstance(e.get("source"),int)):
            seq.append(e)
    return dict(points=[[fr["t"],obs[fr["t"]][0],fr["kills"]] for fr in r["frames"] if fr["t"] in obs],
                errors=r["errors"][:1],events=seq,
                kills=[e for e in r["log"] if e["event"]=="kill" and e["id"]<len(f.battle.DATA["spawns"])])

def analyze():
    result={}
    folder=f.PANELS["ice"]
    for label,obs in f.ev.observations(folder).items():
        plan=f.plan_for(folder,label)
        runs=result[label]={}
        for mode in ("old","release"):
            runs[mode]=trial(plan,obs,mode)
        if runs["old"]["points"]==runs["release"]["points"]:
            del result[label]
            continue
        for mode in ("ally-only","writer-only","direct","direct-writer","direct-retry"):
            runs[mode]=trial(plan,obs,mode)
        delta=[[t,o]+[r["points"][i][2] for r in runs.values()] for i,(t,o,n) in enumerate(runs["old"]["points"])
               if runs["release"]["points"][i][2]!=n]
        print(label,delta,flush=True)
    return result
if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(analyze(),ensure_ascii=False,indent=1),"utf8")
