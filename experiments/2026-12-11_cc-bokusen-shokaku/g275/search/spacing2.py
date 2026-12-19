from spacing import *
from copy import deepcopy
def solutions():
    x=adjust(19.82,4)
    for e,s in zip(x["events"],finalists()["bridge"]["events"]):
        if e["t"]<44 and e.get("value")=="Stone":
            e.update(t=s["t"],pos=s["pos"])
    yield "hybrid",x
    for n in ("base","alt","alt2","warp","skip"):
        p=adjust(19.815,4)
        for e in p["events"][:]:
            if e.get("value")=="Highland":
                if n=="skip":p["events"].remove(e)
                else:e["t"]=87.14+1.56
            if e.get("value")=="Stone":
                if n=="alt" and 27<e["t"]<30:e["pos"]=[9,3]
                if n=="alt2" and 27<e["t"]<30:e["pos"]=[9,4]
                if n=="warp" and e["t"]==45.3:e["t"]=45.1
        yield n,p
if __name__=="__main__":
    with ProcessPoolExecutor(8) as pool:
        rows=list(pool.map(work,((n,p,"plus","product",j)for n,p in solutions()for j in [0,*range(4950,4982)]),chunksize=2))
        stats(rows)
        save("spacing2.json",rows)
