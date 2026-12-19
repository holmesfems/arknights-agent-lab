"""Prespecify archival comparison before decoding observations. Offline only."""
from pathlib import Path
from hashlib import sha256
import json,sys,re
from collections import Counter
from time import perf_counter

ROOT=Path("../../tmp/cc/film")
MODES=("old","direct-tile","direct-water-expose","direct-local-expose")
def read(p):
    return json.loads(p.read_text("utf-8-sig"))

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

def dump(path,data):
    with path.open("x",encoding="utf8") as out:
        json.dump(data,out,ensure_ascii=False,indent=1)

def freeze():
    paths=[*Path("g28").glob("*.py"),*Path("g28").glob("*.json"),
           *Path("g28/motion").glob("*.py"),*Path("g28/motion").glob("*timing.json"),
           Path("g3/mapping.json"),Path("g28/plans/center.json"),Path("g28/ranged/flight_study.py")]
    sources={p.as_posix():digest(p) for p in sorted(paths)}
    candidates={}
    for d in sorted(ROOT.glob("G3A*")):
        if not re.fullmatch(r"G3A[0-9]+",d.name):continue
        k=int(d.name[3:])
        if k<=14 or k in (102,113):continue
        if not all((d/x).exists() for x in ("plan.json","index.jsonl","battle.mp4","battle.frames.csv")):continue
        candidates[d.name]=[digest(d/"plan.json"),digest(d/"index.jsonl")]
    visual=sorted(candidates,key=lambda k:sha256(k.encode()).digest())[:10]
    return dict(modes=list(MODES),sources=sources,candidates=candidates,visual=visual,
                rule="First contiguous single recording through trago_again or 120s. Strict replay. "
                "First complete plan per unique timed command sequence in lexical order. "
                "Report coverage separately. Last successful row per time, common pre-stop samples. "
                "Visual Ines test uses fixed holdout.detect and sequence.compare; no substitution.")

def mapping():
    return {x["gesture"]["id"]:x for x in read(Path("g3/mapping.json")) if "gesture" in x}

def translate(step,t,table):
    key=step["id"]
    if step["op"] in ("run","until"):return None
    ref=table.get(key)
    if ref is None:raise ValueError(key)
    fields=("op","tx","ty","x","y")
    if any(step.get(k)!=ref["gesture"].get(k) for k in fields):raise ValueError(key)
    action=dict(ref["prediction"],t=t)
    if step["op"]=="deploy":
        if step.get("dir") not in ("up","down","left","right"):raise ValueError(key)
        action["facing"]=step["dir"]
    if step.get("lab_pos") and step["lab_pos"]!=action.get("pos"):raise ValueError(key)
    return action

def convert(steps,rows,table):
    plan=read(Path("g28/plans/center.json"))
    events=plan["events"]=[]
    obs={}
    end=-1
    reason="end"
    if not rows or rows[0].get("id")!="initial":return None,"not initial"
    for j,r in enumerate(rows):
        if r.get("error"):
            reason="recorded error"
            break
        t=r.get("game_t")
        if not isinstance(t,(int,float)) or t<end:return None,"clock"
        if t>120:
            reason="120s"
            break
        if j>=len(steps) or (r["id"],r["op"])!=(steps[j]["id"],steps[j]["op"]):
            reason="step mismatch"
            break
        try:action=translate(steps[j],t,table)
        except ValueError:
            reason="unmapped "+r["id"]
            break
        if action:events.append(action)
        end=t
        obs.pop(t,None)
        enemy=r.get("enemies")
        if enemy and enemy[1]!=57:return None,"stage"
        if enemy and r.get("cost") is not None and r.get("deploy_left") is not None:
            obs[t]=[enemy[0],r["cost"],r["deploy_left"]]
        if r["id"]=="trago_again":
            reason="trago_again"
            break
    if end<26 or not obs or not events:return None,"short "+reason
    return (plan,obs,end),reason

def inputs(seal):
    seen=set()
    table=mapping()
    results={}
    for name in seal["candidates"]:
        d=ROOT/name
        rows=[json.loads(s) for s in (d/"index.jsonl").read_text("utf-8-sig").splitlines()]
        case,why=convert(read(d/"plan.json")["steps"],rows,table)
        item=results[name]=dict(reason=why)
        if not case:continue
        plan,obs,end=case
        key=sha256(json.dumps(plan["events"],sort_keys=True).encode()).hexdigest()
        item.update(signature=key,end=end,count=len(plan["events"]))
        if key in seen:
            item["duplicate"]=True
            continue
        seen.add(key)
        item.update(plan=plan,obs=obs)
    return results

def run(record,mode):
    from viewer import f
    from modes import configure
    obs={float(t):v for t,v in record["obs"].items()}
    b=configure(type("Trial",(f.Base,),{"trace_motion":False}),mode)(record["plan"],False)
    start=perf_counter()
    r=b.run(record["end"],sorted(obs),30)
    secs=perf_counter()-start
    samples=[[x["t"],obs[x["t"]],[x["kills"],x["dp"],x["slots"]]] for x in r["frames"]
             if x["t"] in obs and x["t"]<b.t]
    metrics=r["metrics"] or r["partial_metrics"]
    return dict(valid=r["valid"],end=b.t,outcome=r["outcome"],errors=r["errors"][:1],seconds=secs,
                samples=samples,leaks=metrics["leaks"],kills=metrics["kills"])

def replay(data,mode):
    return {k:run(row,mode) for k,row in data.items() if "plan" in row}

def visual(seal,data):
    from holdout import detect,compare
    results={}
    for k in seal["visual"]:
        if "plan" not in data[k]:
            results[k]=dict(skipped=True)
            continue
        plan=data[k]["plan"]
        p=dict(plan,events=[a for a in plan["events"] if a["t"]<26])
        dp={float(t):v[1] for t,v in data[k]["obs"].items() if float(t)<26}
        marks=detect(int(k[3:]))
        results[k]=dict(marks=marks,models={mode:compare(p,dp,marks,mode) for mode in MODES})
        print(k,len(marks),flush=True)
    return results

if __name__=="__main__":
    action=sys.argv[1]
    path=Path(sys.argv[2])
    if action=="freeze":
        seal=freeze()
        print(len(seal["candidates"]),seal["visual"])
        dump(path,seal)
    else:
        seal=read(path)
        current=freeze()
        current["sources"]={p:current["sources"].get(p) for p in seal["sources"]}
        if seal!=current:raise ValueError("archive or model changed")
        data=inputs(seal)
        print(Counter(v["reason"] for v in data.values()),sum("plan" in v for v in data.values()),flush=True)
        if action=="inputs":out=data
        elif action=="visual":out=visual(seal,data)
        elif action in MODES:out=replay(data,action)
        else:raise ValueError(action)
        dump(Path(sys.argv[3]),out)

