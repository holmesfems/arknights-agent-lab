import json, sys, time
from pathlib import Path
sys.path.insert(0,"g28/ranged")
import flight_study as f
def run(mode):
    from modes import configure
    configure(f.Base,mode)
    results={}
    for group,path in f.PANELS.items():
        rows={}
        charts={}
        for k,obs in f.ev.observations(path).items():
            t=time.perf_counter()
            trial,rows[k],_,_=f.run_one(f.shoal,f.plan_for(path,k),k,obs,group=="development",False,hz=30)
            charts[k]=dict(seconds=time.perf_counter()-t,trial=trial,metrics=f.ev.aggregate({k:rows[k]})["all"]["micro"])
        results[group]=dict(charts=charts,metrics=f.ev.aggregate(rows)["all"]["micro"])
    return results
if __name__=="__main__":
    Path(sys.argv[2]).write_text(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=1),"utf8")
