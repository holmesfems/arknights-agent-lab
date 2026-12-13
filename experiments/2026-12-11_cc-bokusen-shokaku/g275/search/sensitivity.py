from explore import CASES, BASE, HERE, b, read, save, ProcessPoolExecutor, table, uniq
from copy import deepcopy

def candidates():
    pool=read(HERE/"pool.json")|read(HERE/"adapted.json")
    for k in BASE:
        yield k,pool[k]
    for filename,count in [("screen.json",4),("refine.json",14)]:
        rows=read(HERE/filename)
        for k in BASE:
            groups=[".0.",".1."] if filename=="screen.json" else ["."]
            for group in groups:
                rr=[r for r in rows if r["name"].startswith(k+group) and r["valid"]]
                for r in sorted(rr,key=lambda x:(-x["defense"],-x["kills"]))[:count]:
                    n=r["name"]
                    q=deepcopy(pool[n])
                    for e in q["events"]:
                        if e.get("value")=="Highland":
                            e["t"]=max(89,e["t"])
                    yield n,q

def main():
    with ProcessPoolExecutor(5) as pool:
        plans=uniq(candidates())
        save("shortlist.json",plans)
        table(pool,plans,[(k,0,0)for k in CASES]+[("C",s,0) for s in range(1,5)]+[("C",0,s) for s in range(1,5)],"sensitivity.json")

if __name__=="__main__": main()
