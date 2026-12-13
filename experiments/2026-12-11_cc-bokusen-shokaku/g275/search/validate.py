"""Separate validation sequences. Model variants are stress tests, not random draws."""
from explore import HERE, b, CASES, read, save, table, ProcessPoolExecutor, trial

from statistics import median
from collections import Counter
import sys

def contenders():
    shortlist=read(HERE/"shortlist.json")
    result={}
    for label,n in {"relay":"D02.channel176","east":"seven23.channel649","water":"water8.wide.123.110.1.simple"}.items():
        p=shortlist[n]
        result[label]=p
    return result

def conditions():
    return [(k,s,0)for k in CASES for s in range(2750,2766)] + [
        (k,s,s+2000) for k in ("C","product","double") for s in range(2750,2766)]

def summarize(rows):
    summary={}
    for label in dict.fromkeys(r["name"] for r in rows):
        data=summary[label]={}
        for key,jit in dict.fromkeys((r["case"],bool(r["jitter"])) for r in rows):
            batch=[r for r in rows if r["case"]==key and bool(r["jitter"])==jit and r["name"]==label]
            passed=[r for r in batch if r["valid"]]
            times=[r["defense"] for r in passed]
            data[key+("+j" if jit else "")]=dict(n=len(batch),ok=len(passed),reasons=Counter(r["failure"] for r in batch if r["failure"]),
                    low=min(times,default=None),median=median(times) if times else None,high=max(times,default=None),
                    kills=median(r["kills"]for r in passed) if times else None,
                    outcomes=Counter(r["outcome"]for r in passed))
    return summary

def enable_plus():
    import inscription, explore
    explore.b=inscription

if __name__=="__main__":
    plus="--plus" in sys.argv
    if plus:
        enable_plus()
    out="plus" if plus else "validation"
    plans=contenders()
    if not plus:
        for n,p in plans.items():save(n+".json",p)
    with ProcessPoolExecutor(5,initializer=enable_plus if plus else None) as pool:
        rows=table(pool,plans,conditions(),out+".json")
    save(out+"_summary.json",summarize(rows))
    if plus:
        with ProcessPoolExecutor(5,initializer=enable_plus) as pool:
            table(pool,read(HERE/"shortlist.json"),[(k,0,0) for k in ("C","product","double")],"plus_screen.json")
