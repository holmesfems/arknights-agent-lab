"""Strict offline search. Launch from experiment root. Never imports a device driver."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from collections import Counter
import random, sys, json
HERE = Path(__file__).resolve().parent
G = HERE.parent
sys.path.insert(0,str(G))
import battle as b
assert b.MODEL["paired_slow"]==.075
BASE = ("D02","seven23","water8")
CASES = {
    "C": {},
    "product": dict(paired_slow=1),
    "double": dict(paired_slow=1,stone_layers=2),
    "swim": dict(stage={"swim_rule":"reachable"}),
    "splash": dict(nerve_splash=1.5),
    "fuse": dict(stone_delay=1.35),
    "seal": dict(stage={"cage_seals":True}),
    "30hz": dict(hz=30),
}

def save(name,data):
    (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=1,allow_nan=False),encoding="utf8")

def read(path):
    return json.loads(path.read_text(encoding="utf8"))

def original(k):
    p=read(G.parent/"battle_plans"/(k+".json"))
    if k=="D02":
        for e in p["events"]:
            if e.get("value")=="ReleaseCage": e["pos"]=[6,3]
    return p

def trial(job):
    name,p,key,seed,jitter=job
    cfg=CASES[key].copy()
    q=dict(p,seed=seed)
    q["stage"]=cfg.pop("stage",{})
    hz=cfg.pop("hz",10)
    q["model"]=cfg
    if jitter:
        # Delay groups, preserving equal timestamps and action order. No automatic CD repair.
        rng=random.Random(jitter)
        ev=q["events"]=[]
        last=0
        shifts={}
        for e in p["events"]:
            t=e["t"]
            if t not in shifts: shifts[t]=rng.uniform(-.05,.05)
            last=max(last,round(t+shifts[t],3))
            ev.append(dict(e,t=last))
    r=b.simulate(q,210,hz=hz)
    m=r["metrics"]
    assert r["valid"] == bool(m)
    err=r["errors"][:1]
    return dict(name=name,case=key,seed=seed,jitter=jitter,valid=r["valid"],outcome=r["outcome"],
                end=r["frames"][-1]["as_of"] if r["frames"] else None,
                failure=err[0]["reason"] if err else (None if m else "unfinished"),
                defense=m and m["defense"],kills=m and m["kills"],cause=m and m["cause"],
                wang_death=next((e["t"] for e in r["log"] if e["event"]=="death" and e["name"]==b.WANG),None))

def new_plan(k,ambush,cast,aux,variant):
    p=original(k)
    water=k=="water8"
    ev=p["events"]=[e for e in p["events"] if e["t"]<139 and e.get("value") not in ("ReleaseCage","Clone","Copy")
                    and e["t"]!=107.29]
    i=0
    for e in ev:
        n=e.get("name")
        if ambush:
            if n==b.WANG:e["pos"]=[2,1]
            if n==b.MANTRA and e["op"]=="deploy":e["pos"]=[1,1]
            if e.get("value")=="Stone" and e["t"]<45:
                e["t"]=round(20.15+4.07*i,2)
                i+=1
        if n==b.TRAG and e["op"]=="skill" and e["t"]>100:e["t"]=cast
    if ambush:
        ev.append(dict(t=45.3,op="device",value="Stone",pos=[0,2]))
    if not water:
        if variant=="shaft":ev.append(dict(t=123.5,op="device",value="Drone",pos=[3,1]))
        if variant=="drone":
            ev[:]=[e for e in ev if e.get("value")!="Drone"]
            ev.append(dict(t=123.5,op="device",value="Drone",pos=[3,1]))
        if variant=="hold":
            ev[:]=[e for e in ev if e["op"]!="retreat" or e["name"]!=b.INES]
        ev.append(dict(t=aux,op="skill",name=b.MAG,slot=1))
    else:
        if variant=="copy":
            ev.extend(e for e in original(k)["events"] if e.get("value") in ("Clone","Copy"))
        if variant=="swap":
            # Preserve the reserve and swap assumptions in contract five.
            ev[:]=[e for e in ev if e.get("name")!=b.MU]
            p["loadout"][b.MAG]=1
            ev.extend([dict(t=111.15,op="deploy",name=b.MAG,pos=[2,2],facing="up"),
                       dict(t=117,op="device",value="Drone",pos=[3,1]),
                       dict(t=aux,op="skill",name=b.MAG,slot=1)])
        if variant=="decoy":
            ev.extend([dict(t=119.68,op="device",value="Clone",pos=[5,2],facing="left")])
        for e in ev:
            if e.get("name")==b.MU and e["op"]=="skill":e["t"]=aux
            if e["op"]=="retreat" and e["name"]==b.INES:e["t"]=109.5 if aux>130 else 108.14
    ev.sort(key=lambda e:e["t"])
    return p

def candidates():
    for k in BASE:
        p=original(k)
        yield k,p
        # Full length changes, including deployment order, timing, facing, tile and withdrawal.
        for i,e in enumerate(p["events"]):
            if e["op"]=="deploy":
                for facing in b.DIRECTIONS:
                    if facing!=e["facing"]:
                        q=deepcopy(p)
                        q["events"][i]["facing"]=facing
                        yield f"{k}.face{i}.{facing}",q
                for j in range(i):
                    if p["events"][j]["op"]=="deploy" and p["events"][j]["name"]!=e["name"]:
                        q=deepcopy(p)
                        a,c=q["events"][i],q["events"][j]
                        a["t"],c["t"]=c["t"],a["t"]
                        q["events"].sort(key=lambda z:z["t"])
                        yield f"{k}.order{j}-{i}",q
            if e["op"]=="retreat":
                for shift in [-1,1]:
                    q=deepcopy(p)
                    q["events"][i]["t"]+=shift
                    q["events"].sort(key=lambda z:z["t"])
                    yield f"{k}.retreat{i}.{shift}",q
        variants=("copy","decoy","swap","simple") if k=="water8" else ("shaft","drone","hold","simple")
        for ambush,cast,aux,v in product((0,1),(105.55,108.03,110.1,112.1,114.1,116.1,118.1,121.1),(123,129,135,140),variants):
            yield f"{k}.{ambush}.{cast}.{aux}.{v}",new_plan(k,ambush,cast,aux,v)

def uniq(seq):
    out={}
    seen=set()
    for k,p in seq:
        serial=json.dumps(p,sort_keys=True)
        if serial not in seen:
            assert k not in out
            out[k]=p
            seen.add(serial)
    return out

def table(pool,plans,conditions,filename):
    rows=list(pool.map(trial,((n,p,*cond) for n,p in plans.items() for cond in conditions),chunksize=3))
    save(filename,rows)
    print(filename,len(rows),Counter(r["failure"] for r in rows),flush=True)
    return rows

def main():
    with ProcessPoolExecutor(5) as pool:
        plans=uniq(candidates())
        save("pool.json",plans)
        nom=table(pool,plans,[("C",0,0)],"screen.json")
        old=read(G.parent/"g25_next/results/search.json")["summary"]["top"]
        raw=read(G.parent/"g25_next/results/search_plans.json")
        table(pool,{"old"+str(i):raw[i] for i in old},[(k,0,0) for k in ("C","product","double")],"legacy.json")

if __name__=="__main__": main()
