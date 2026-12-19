"""Run from the experiment root: python -B -X utf8 g275/r50/study.py [main|sensitivity|details]."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
from pathlib import Path
import json
import random
import sys

from model import OUT, ROOT, MODELS, DATA, inputs, HOS, TRAG
from battle_view import write

N = len(DATA["spawns"])
def read(p):
    return json.loads(p.read_text(encoding="utf8"))

def save(name,data):
    (OUT / (name+".json")).write_text(json.dumps(data,ensure_ascii=False,indent=1,allow_nan=False)+"\n",encoding="utf8")

def jitter(p, radius):
    rng = random.Random(900000+p["seed"])
    times = sorted({a["t"] for a in p["events"]})
    # Same-tick gestures stay together. Never reverse the original input order.
    last = 0
    shifted = {}
    for t in times:
        last = max(last, round(t+rng.uniform(-radius,radius),2)) if t else 0
        shifted[t] = last
    return dict(p,events=[dict(a,t=shifted[a["t"]]) for a in p["events"]])

def assess(model, seed, *, p=None, hz=10, radius=0, detail="", **switches):
    plan = dict(p or inputs(),seed=seed)
    if radius:
        plan = jitter(plan, radius)
    cls = type("Scenario",(MODELS[model],),switches)
    b = cls(plan)
    obs = {t:v for t,_,*v in read(ROOT/"g25_run50/observed.json")["observations"]}
    samples = set(obs) | {192.3,180,300,300.3}
    if detail:
        samples.update(i/2 for i in range(661))
    r = b.run(330,samples,hz)
    end = b.finish or b.t
    summary = dict(seed=seed, strict=r["outcome"], prefix=r["outcome"], executed=len(b.actions),
        total=len(plan["events"]),kills=b.kills,life=b.life,finish=b.finish,end=end,
        leak=b.leaks[:1],errors=b.errors,dp=b.dp,slots=b.slots())
    if b.finish is not None:
        prefix = [a for a in plan["events"] if a["t"]<=b.finish]
        replay = cls(dict(plan,events=prefix))
        checked = replay.run(330,[],hz)
        assert checked["outcome"]=="VICTORY" and checked["complete"] and checked["valid"]
        assert not replay.errors and replay.life==1 and replay.kills==N and replay.finish==b.finish
        assert replay.log==b.log and replay.stage.events==b.stage.events and len(prefix)==len(b.actions)
        summary["prefix"] = checked["outcome"]
    frames = {x["t"]:x for x in r["frames"] if x["t"]<=end}
    if detail and end not in frames:
        # Contact freezes combat after victory. Append its exact terminal state.
        snap = cls(plan)
        again = snap.run(330,[end],hz)
        assert snap.finish == end and snap.log == b.log
        frames[end] = next(x for x in again["frames"] if x["t"]==end)
    rows = [[t,v,[frames[t][k] for k in ("kills","dp","slots")]] for t,v in obs.items() if t in frames]
    events = b.log
    spawn = {x["id"]:x for x in events if x["event"]=="spawn"}
    kills = [x for x in events if x["event"]=="kill" and x["id"]<N]
    summary.update(
        n=len(rows),abs_error=[sum(abs(a[j]-c[j]) for _,a,c in rows) for j in range(3)],
        t56=kills[55]["t"] if len(kills)>=56 else None,
        alive192=[n for n in [TRAG,HOS] if n in frames[192.3]["units"]] if 192.3 in frames else None,
        extra=Counter(e["name"] for i,e in spawn.items() if i>=N),
        remaining=Counter(e["name"] for i,e in b.enemies.items() if i>=N),
        stamps=[dict(t=stamp["t"],upper=any(e["name"]=="餉事" and e["pos"]==(6,0)
                    and stamp["t"]<=e["t"]<stamp["t"]+1 for e in spawn.values()),
                    frog=any(spawn[i]["name"]=="旺財" for i in stamp["cages"].get(b.cage_name((6,0)),())))
                for stamp in b.stamps if stamp["t"] in (180,300) and end>=stamp["t"]+.3])
    if detail:
        # No observation contributes a simulation time step or a state correction.
        save(detail,dict(summary=summary,model=model,plan=plan,switches=switches,hz=hz,
            actions=b.actions,stats=b.stats,observations=rows,stamps=b.stamps,log=b.log,
            stage=b.stage.events,death=b.deaths,
            wave=[dict(i=i,origin=s["origin"],name=spawn.get(i,{}).get("name"),
                spawn=spawn.get(i,{}).get("t"),kill=next((x["t"] for x in kills if x["id"]==i),None))
                for i,s in enumerate(DATA["spawns"])],
            timeline=[dict(t=t,kills=x["kills"],dp=x["dp"],slots=x["slots"],units=x["units"])
                      for t,x in frames.items() if t%10==0 or t==end]))
        r["frames"] = list(frames.values())
        write(r,OUT/(detail+".html"))
    return summary

def task(args):
    model, seed, options = args
    return assess(model,seed,**options)

def batch(groups, filename):
    outputs = {}
    with ProcessPoolExecutor(max_workers=5) as pool:
        for name,model,seeds,opts in groups:
            trials = list(pool.map(task,[(model,i,opts) for i in seeds]))
            outputs[name] = dict(model=model,options=opts,trials=trials)
            print(name, Counter(x["strict"] for x in trials),Counter(x["prefix"] for x in trials),flush=True)
            save(filename,outputs)

if __name__=="__main__":
    mode = sys.argv[1] if len(sys.argv)>1 else "main"
    if mode=="main":
        batch([(tag+"_"+m,m,seeds,{}) for tag,seeds in
               [("common",range(2000,2256)),("fresh",range(27500,27628))] for m in "ABC"],"results")
        old = read(ROOT/"g25_run50/contact_results.json")["groups"]["replication"]["trials"]
        new = read(OUT/"results.json")["common_A"]["trials"]
        for x,y in zip(old,new,strict=True):
            assert all(x[k]==y[k] for k in ("strict","prefix","seed","kills","life","finish"))
        print("All paired A outcomes and final counts matched.")
    elif mode=="sensitivity":
        tests = dict(base={},late=dict(snapshot=False),neutral=dict(cage_ally=False),
          no_rank=dict(rerank=False),legacy_pull=dict(pull=False),hp3=dict(cage_contract=False),
          refresh=dict(refresh_empty=False),reachable=dict(surface=False),guard=dict(protect=False),
          required=dict(wait_for_extra_fish=True),jump=dict(jump_window=0),center=dict(suppress_touch=False),
          cuts5=dict(hz=5),cuts20=dict(hz=20),cuts30=dict(hz=30),noise05=dict(radius=.05),
          noise10=dict(radius=.1),noise20=dict(radius=.2))
        batch([(k,"C",range(2000,2016),v) for k,v in tests.items()],"sensitivity")
    elif mode=="details":
        results = read(OUT/"results.json")
        for m in "ABC":
            assess(m,16,detail=m+"_16")
            if m=="A":
                continue
            rows = results["common_"+m]["trials"]+results["fresh_"+m]["trials"]
            win = max(rows,key=lambda x:(x["strict"]=="VICTORY",x["prefix"]=="VICTORY",x["kills"],x["end"]))
            assess(m,win["seed"],detail=m+"_best")
    else:
        raise SystemExit("main | sensitivity | details")

