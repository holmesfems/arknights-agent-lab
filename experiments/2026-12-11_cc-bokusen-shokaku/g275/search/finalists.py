from joint import early
from validate import *

def finalists():
    batch=dict(early())
    return {
        "bridge":batch["relay_118_121.7_32"],
        "net":batch["relay_112_121.7_62"],
        "west":read(HERE/"shortlist.json")["D02.channel82"]
    }

if __name__=="__main__":
    plans=finalists()
    for n,p in plans.items():save(n+".json",p)
    for plus in [True,False]:
        with ProcessPoolExecutor(5,initializer=enable_plus if plus else None) as pool:
            tag="final_plus" if plus else "final_c"
            tests=[(k,s+100,0 if not j else j+100)for k,s,j in conditions()]
            rows=table(pool,plans,tests,tag+".json")
            save(tag+"_summary.json",summarize(rows))
