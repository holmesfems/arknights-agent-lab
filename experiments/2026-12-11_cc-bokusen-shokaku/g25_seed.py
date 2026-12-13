"""Paired evaluation of the base, nominal and maximin candidates at 200 seconds."""
from concurrent.futures import ProcessPoolExecutor
from g25_eval import OUT,read,save
from battle import simulate


def check(job):
    i,seed,p=job
    r=simulate(dict(p,seed=seed),200)
    return dict(i=i,seed=seed,valid=r["valid"],outcome=r["outcome"],errors=r["errors"][:1],
                end=r["frames"][-1]["t"],cause=r["metrics"] and r["metrics"]["cause"])


if __name__=="__main__":
    s=read(OUT/"search.json")
    plans=read(OUT/"search_plans.json")
    ids=[0,s["summary"]["top"][0],s["stats"][0]["i"]]
    with ProcessPoolExecutor(4) as pool:
        rows=list(pool.map(check,((i,seed,plans[i]) for seed in range(32) for i in ids)))
    save("seed.json",rows)
