"""Stress the nominal script outside its optimization envelope. Do not reschedule CD misses."""
from finalists import finalists
from validate import *
from random import Random

def shift(plan,seed):
    rng=Random(seed)
    q=dict(plan)
    delta={}
    t=0
    q["events"]=[]
    for e in plan["events"]:
        original=e["t"]
        if original not in delta:delta[original]=rng.uniform(-.1,.1)
        t=max(t,round(original+delta[original],3))
        q["events"].append(dict(e,t=t))
    return q

if __name__=="__main__":
    p=finalists()["bridge"]
    with ProcessPoolExecutor(3,initializer=enable_plus) as pool:
        out=list(pool.map(trial,((str(j),shift(p,j),"C",j-2000,0) for j in range(4950,5014))))
        save("stress.json",out)
        print(Counter(r["failure"] for r in out))
