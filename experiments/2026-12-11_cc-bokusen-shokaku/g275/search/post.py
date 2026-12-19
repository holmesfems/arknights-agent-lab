"""Out-of-selection sensitivity to post-seal P. Reachable is already the default, so compare surface."""
from finalists import finalists
from validate import *
import prts_model
import explore

def select_p():
    explore.b=prts_model
    CASES["surface"]=dict(stage={"swim_rule":"surface"})

if __name__=="__main__":
    plans=finalists()
    probes=[("surface" if k=="swim" else k,s+100,j+100 if j else 0)for k,s,j in conditions()]
    select_p()
    for n,p in plans.items():
        r=prts_model.simulate(p,210)
        print(n,prts_model.brief(r),flush=True)
    with ProcessPoolExecutor(6,initializer=select_p) as pool:
        rows=table(pool,plans,probes,"final_p.json")
    save("final_p_summary.json",summarize(rows))
