"""Plan-only audit by default. Explicit --after-freeze reads reserved records."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
ROOT = LAB.parents[1]/"tmp/cc/seven/attempts"
OUT = HERE/"secondary"
RESERVED = HERE/"reserve.json"
KNOWN = {"2cd64e220c77cdd3":"LAB.md", "c29b98b801791883":"ice.md"}
LOAD = {"クロージャ":2,"イネス":2,"トラゴーディア":3,"凛御シルバーアッシュ":3,
        "マントラ":3,"ミュルジス":3,"ウァン":2,"バグパイプ":3}
DEPLOY = {
    "closure":("クロージャ",14), "ines":("イネス",8), "ines_back":("イネス",12),
    "shadow":("イネス",0), "ines_pull":("イネス",8), "wang":("ウァン",20),
    "trago":("トラゴーディア",15), "silver_open":("凛御シルバーアッシュ",11),
    "silver":("凛御シルバーアッシュ",11), "mantra":("マントラ",3),
    "mu_first":("ミュルジス",9), "muelsyse":("ミュルジス",9),
}
LEAVE = {"leave_silver":"凛御シルバーアッシュ","bye_silver":"凛御シルバーアッシュ",
         "retire_ines":"イネス"}
DEVICES = {"center":"Center","reset_center":"ResetCenter","release_middle":"ReleaseCage",
           "knife":"Knife","knife2":"Knife","fortune":"Fortune","mountain":"Highland",
           "clone":"Clone","mag_copy":"Copy","copy_mag":"Copy"}
SELECT = {"reset_center":(2,0),"release_middle":(5,3)}
TILES = {
    (630,463):(2,3),(762,246):(3,0),(762,240):(3,0),(744,464):(3,3),
    (652,312):(2,1),(647,389):(2,2),(479,497):(0,3),(845,295):(4,1),
    (563,321):(1,1),(665,245):(2,0),(455,580):(0,4),(506,273):(0,0),
    (1033,209):(6,0),(747,320):(3,1),(747,318):(3,1),(1033,365):(6,2),
    (1145,401):(7,2),(1145,425):(7,3),(1420,638):(9,5),(1360,425):(9,3),
    (1375,458):(9,3),(1030,294):(6,1),(1126,212):(7,0),(739,464):(3,3),
    (843,375):(4,2),(748,394):(3,2),(748,387):(3,2),(941,372):(5,2),(944,374):(5,2),
}


def read(path, expected=None):
    raw = path.read_bytes()
    if expected and sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Source hash mismatch: {path}")
    return json.loads(raw.decode("utf-8-sig"))


def save(key,data):
    (OUT/f"{key}.json").write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8")


def operation(step,t,load):
    op,k = step["op"],step["id"]
    if op in ("run","until") or k=="copy":  # selection; next action confirms copy
        return None
    if op=="retreat":
        return dict(t=t,op=op,name=LEAVE[k])
    if op=="skill":
        code = next(x for x in ("closure","trago","silver","mantra","mu","ines") if k.startswith(x))
        name = DEPLOY["muelsyse" if code=="mu" else code][0]
        return dict(t=t,op=op,name=name,slot=load[name])
    pos = list(SELECT[k] if k in SELECT else TILES[step["tx"],step["ty"]])
    if op=="deploy" or k=="shadow":
        name,cost = DEPLOY[k]
        return dict(t=t,op="deploy",name=name,cost=cost,facing=step["dir"],pos=pos)
    if op not in ("device","withdraw_token"):
        raise ValueError(step)
    value = "Stone" if step.get("expect_stone_cooldown") else DEVICES[k]
    event = dict(t=t,op="device",pos=pos,value=value,cost={"Knife":20,"Stone":2}.get(value,0))
    if value in ("Clone","Copy"):
        event["facing"] = step["dir"]
    return event


def reason(key,group,ids):
    if key in KNOWN:
        return "previously referenced in "+KNOWN[key]
    if group=="back":
        return None
    if "line" in ids or "texas" in ids:
        return "line/texas family"
    if any(k not in ids for k in ("silver_open","shadow","silver3")) or not (
            ids.index("silver_open") < ids.index("shadow") < ids.index("silver3")):
        return "not silver_open then shadow then silver3"


def schedule():
    for key,meta in sorted(read(RESERVED).items()):
        group = meta["group"]
        if group not in ("back","silver"):
            continue
        folder = ROOT/key
        steps = read(folder/"plan.json",meta["files"]["plan.json"])["steps"]
        ids = [s["id"] for s in steps]
        exclusion = reason(key,group,ids)
        load = dict(LOAD)
        if group=="silver":
            load["イネス"] = 3
        if not exclusion:
            assert len(ids)==len(set(ids)) and ids[0]=="initial" and steps[0]["ms"]==130
            for s in steps:
                operation(s,0,load)
        for name,h in sorted(meta["files"].items()):
            if name!="plan.json":
                yield (group,key,folder/name,h,steps,load,exclusion)


def prefix(entry,steps,load):
    rows = entry.get("rows",[])
    if entry.get("mode") not in ("start","retry") or entry.get("from_id") not in (None,"initial"):
        return None,"continued or unverified start"
    if not rows or rows[0].get("id")!="initial" or rows[0].get("game_t")!=.13:
        return None,"missing 0.130 opening"
    events,obs,signature = [],[],[]
    end = 0
    for i,r in enumerate(rows):
        if r.get("error"):
            break
        if i>=len(steps) or (steps[i]["id"], steps[i]["op"])!=(r.get("id"),r.get("op")):
            return None,"not contiguous plan prefix"
        t = r.get("game_t")
        if not isinstance(t,(float,int)) or t<end:
            return None,"invalid time"
        end = t
        e = operation(steps[i],t,load)
        if e:
            events.append(e)
        enemy = r.get("enemies")
        if enemy and enemy[1]!=57:
            return None,"other stage total"
        if enemy and r.get("cost") is not None and r.get("deploy_left") is not None:
            obs.append([t,r["id"],enemy[0],r["cost"],r["deploy_left"]])
        signature.append([r["id"],t,enemy,r.get("cost"),r.get("deploy_left")])
    if not events or not obs:
        return None,"no action or no complete observations"
    fp = sha256(json.dumps(signature,ensure_ascii=False).encode()).hexdigest()
    plan = dict(contract="five",loadout=load,events=events)
    measured = dict(observations=obs,end=end,last_step=r["id"],error=r.get("error"),
                    censored=True,last_observed=obs[-1][0])
    return (plan,measured,fp),None


def extract():
    OUT.mkdir(exist_ok=True)
    observed,audit,files,seen = {},[],{},{}
    for group,key,path,h,steps,load,skip in schedule():
        rec = dict(group=group,plan=key,log=path.name,sha256=h)
        audit.append(rec)
        if skip or h in files:
            rec["reason"] = skip or "same file as "+files[h]
            continue
        label = f"{group}_{key}_{path.stem}"
        files[h] = label
        entry = read(path,h)
        rec["mode"] = entry.get("mode")
        payload,err = prefix(entry,steps,load)
        if err:
            rec["reason"] = err
            continue
        plan,actual,fp = payload
        if fp in seen:
            rec["reason"] = "identical successful rows to "+seen[fp]
            continue
        seen[fp] = label
        rec.update(label=label,reason="included",rows_sha256=fp)
        save(label,plan)
        observed[label] = actual
    save("audit",audit)
    save("observed",observed)
    print(Counter((r["group"],r["reason"]) for r in audit))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--after-freeze",action="store_true")
    if parser.parse_args().after_freeze:
        extract()
    else:
        print(Counter((g,why or "candidate") for g,*_,why in schedule()))

