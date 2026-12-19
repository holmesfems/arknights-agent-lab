"""Paired removal experiment: retain cost checks on devices only; pay real computed prices."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from statistics import mean
import itertools
import sys
from model import (inputs, OUT, CLOSURE, INES, EY, SAI, TRAG, MANTRA, HOS, BAG, ASH)
from engine import EXU, SUZU, ASC, KAL
from study import assess, save, read

def remove(*drop):
    p = inputs()
    for n in drop:
        del p["loadout"][n]
    owners = {"Center":CLOSURE,"Anchor":KAL,"Delivery":EXU}
    actions = []
    for a in p["events"]:
        if a.get("name") in drop or owners.get(a.get("value")) in drop:
            continue
        if a["op"]=="deploy":
            if KAL in drop and a["name"] in (TRAG,MANTRA) and a["cost"]==0:
                continue
            del a["cost"]
        actions.append(a)
    return dict(p,events=actions)

def check(task):
    key,p,seeds,options = task
    rows = [assess("C",s,p=p,**options) for s in seeds]
    print(key,[(r["end"],r["kills"],r["prefix"],r["errors"][:1]) for r in rows[:2]],flush=True)
    return key,rows

def group(plans,seeds,file,opts=None):
    tasks = [(k,p,seeds,opts or {}) for k,p in plans.items()]
    with ProcessPoolExecutor(max_workers=4) as pool:
        score = dict(pool.map(check,tasks))
    save(file,dict(plans=plans,results=score,options=opts or {}))
    return score

if __name__=="__main__":
    if sys.argv[1]=="remove":
        plans={"full": inputs(), **{n:remove(n) for n in inputs()["loadout"]}}
        for names in [(EY,EXU),(EY,ASC),(EXU,HOS),(EY,KAL),(BAG,SAI),(KAL,EXU),(EY,SUZU)]:
            plans["+".join(names)] = remove(*names)
        group(plans,[16,2000,2038,2241],"remove")

    elif sys.argv[1]=="search":
        plans = {}
        for ash_pos,t,cast,ret in itertools.product([[5,0],[6,1],[3,0]],[158,163,166],[191,194,197,199],[207,211]):
            if t+25>cast: continue
            p=remove(ASC)
            for a in p["events"]:
                if a.get("name")==ASH and a["op"]=="deploy" and a["t"]>150:
                    a.update(pos=ash_pos, facing="right" if ash_pos[1]==0 else "down")
            p["events"].extend([dict(op="deploy",name=EY,t=t,pos=[4,1],facing="right"),
                dict(op="skill",name=EY,t=cast,slot=3),dict(op="retreat",name=EY,t=ret)])
            p["events"].sort(key=lambda x:x["t"])
            plans[f"volcano_{ash_pos[0]}_{t}_{cast}_{ret}"]=p
        for m,tr,h in itertools.product([99.5,103,106,109,111.92],[97,102,105,108,112.43],[101,105.91,110]):
            p=remove(EY)
            for a in p["events"]:
                if a["op"]=="skill" and 100<a["t"]<113:
                    a["t"]={MANTRA:m,TRAG:tr,HOS:h}[a["name"]]
            p["events"].sort(key=lambda x:x["t"])
            plans[f"timing_{m}_{tr}_{h}"]=p
        group(plans,[16,2000],"search")
    elif sys.argv[1]=="bridge":
        plans = {}
        # Bring forward the S3 pair and trigger a fresh stun with an ally skill.
        for drop,m,tr,hos in itertools.product([(),(ASC,),(EY,)], [101,104,106,108,111.92],[104,108,112.43],[179,182,185.48]):
            p=remove(*drop)
            for a in p["events"]:
                if a["op"]=="skill" and 110<a["t"]<113:
                    a["t"]={MANTRA:m,TRAG:tr}[a["name"]]
                if a["op"]=="skill" and 170<a["t"]<198:
                    a["t"]={MANTRA:m+80.25,TRAG:tr+59.15,HOS:hos,ASC:196.95}[a["name"]]
                if a.get("name")==ASH and a["op"]=="deploy" and a["t"]>150 and ASC in drop:
                    a.update(pos=[5,0],facing="right")
            p["events"].sort(key=lambda x:x["t"])
            plans[f"{drop[0] if drop else 'full'}_{m}_{tr}_{hos}"]=p
        group(plans,[16,2000],"bridge")

    elif sys.argv[1]=="delay":
        plans = {}
        for drop,delay,stop in itertools.product([(),(ASC,)], [1,2,3,3.8,4.5,5],[181.6,182.1,182.6,183.2,184,185.48]):
            p=remove(*drop)
            for a in p["events"]:
                if a.get("name")==SUZU and a["t"]>=175:
                    a["t"]=round(a["t"]+delay,2)
                if a.get("stop") and a["t"]>170:
                    a["t"]=stop
                if a.get("name")==ASH and a["op"]=="deploy" and a["t"]>150 and ASC in drop:
                    a.update(pos=[5,0],facing="right")
            p["events"].sort(key=lambda x:x["t"])
            plans[f"{drop[0] if drop else 'full'}_{delay}_{stop}"]=p
        group(plans,[16,2000,2038,2241],"delay")
    elif sys.argv[1]=="confirm":
        chosen = read(OUT/"delay.json")["plans"]
        plans={"full":inputs(),"remove":remove(ASC),"late":chosen["アスカロン_4.5_182.6"],
               "full_late":chosen["full_2_182.1"]}
        for k in ("late","full_late"):
            save(k+"_plan",plans[k])
        for tag,opts in [("nominal",{}),("coarse",dict(hz=5)),("fine",dict(hz=20)),
                        ("jitter",dict(radius=.05)),("hp3",dict(cage_contract=False))]:
            group(plans,list(range(28000,28016)),"confirm_"+tag,opts)
