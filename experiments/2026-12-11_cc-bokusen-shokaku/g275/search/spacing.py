from finalists import finalists
from explore import HERE, save, read, trial, ProcessPoolExecutor, b
from stress import shift
from collections import Counter
from itertools import product
import inscription,prts_model,explore

def adjust(start=19.9,y=3,ines=12.42,late=113.75,warp=45.3):
    p=finalists()["bridge"]
    i=j=0
    for e in p["events"]:
        if e["op"]=="skill" and e.get("name")==b.INES and e["t"]<20:e["t"]=ines
        if e.get("value")!="Stone":continue
        if e["t"]<44:
            e["t"]=round(start+i*4.21,2)
            if i==3:e["pos"]=[9,y]
            i+=1
        elif e["t"]<46:e["t"]=warp
        elif e["t"]>110:
            e["t"]=round(late+j*4.21,2)
            j+=1
    p["events"].sort(key=lambda e:e["t"])
    return p

def work(job):
    k,p,mode,key,j=job
    explore.b=inscription if mode=="plus" else prts_model
    r=trial((k,shift(p,j) if j else p,key,j-2000 if j else 0,0))
    return dict(r,mode=mode,shift_seed=j)

def stats(out):
    for name in dict.fromkeys(x["name"]for x in out):
        for m in ["plus","P"]:
            for key in ["C","product"]:
                group=[r for r in out if r["name"]==name and r["mode"]==m and r["case"]==key]
                if group:print(name,m,key,Counter((r["failure"],round(r["end"])) if r["failure"] else "pass" for r in group),flush=True)

if __name__=="__main__":
    tests={}
    for i,args in enumerate(product([19.75,19.85,19.9,19.94,20.1],[3,4,5],[12.2,12.42])):
        p=adjust(*args)
        tests[str(args)]=p
    with ProcessPoolExecutor(7) as pool:
        rows=list(pool.map(work,((n,p,"plus","product",j)for n,p in tests.items()for j in [0,*range(4950,4962)]),chunksize=3))
        stats(rows)
        save("spacing_probe.json",rows)
