from validate import *
from copy import deepcopy

def early():
    for n,p in contenders().items():
        if n=="water": continue
        for t in [121.7,123.1,124.5,126.6,127.9]:
            for tr in [106,109,112,114,116,118,120,122]:
                for pos in [[3,2],[6,2],[6,0],[5,2]]:
                    q=deepcopy(p)
                    for e in q["events"]:
                        if e.get("value")=="Drone":e["pos"]=pos
                        if e.get("value")=="Highland":e["t"]=88.84
                        if e["op"]=="skill" and e["t"]>100:
                            if e["name"]==b.TRAG:e["t"]=tr
                            if e["name"]==b.MAG:e["t"]=t
                    q["events"].sort(key=lambda x:x["t"])
                    yield f"{n}_{tr}_{t}_{pos[0]}{pos[1]}",q

if __name__=="__main__":
    plans=dict(early())
    for plus in [True,False]:
        with ProcessPoolExecutor(5,initializer=enable_plus if plus else None) as pool:
            rows=table(pool,plans,[("C",0,0)],"joint_plus.json" if plus else "joint_c.json")
        plans={r["name"]:plans[r["name"]]for r in rows if r["valid"]}
