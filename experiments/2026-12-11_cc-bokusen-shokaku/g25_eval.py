"""Offline, read-only scoring. Run separately with --old to isolate imports."""
import argparse
import csv
import hashlib
import json
import math
import sys
import time
from itertools import combinations
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "g25_results"
DEV = ROOT / "battle_plans"
DATA = ROOT / "g25_data"
VIDEO = ROOT / "gemini_review_out/dataset"
BANDS = (0, 30, 60, 100, 140)
FIELDS = ("kills", "dp", "slots")
LEAK = {"water8":156.72, "D02":169.37}
# Hand labels. Presence at a single visible frame is not continuous survival.
PRESENCE = {"D02":[(150,"バグパイプ",1),(155,"トラゴーディア",1)],
            "seven23":[(155,"トラゴーディア",1)], "water8":[(155,"トラゴーディア",1)],
            "E05":[(99.7,"イネス",0),(115,"トラゴーディア",1),(117,"トラゴーディア",0)]}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(name, obj):
    (OUT/name).write_text(json.dumps(obj, ensure_ascii=False, indent=1, allow_nan=False)+"\n",encoding="utf8")


def avg(xs):
    xs = list(xs)
    return round(mean(xs), 5) if xs else None


def summary(xs):
    xs = list(xs)
    return dict(n=len(xs), mean=avg(xs))


def observations(folder):
    return {k:{t:[a,b,c] for t,_,a,b,c in v["observations"]}
            for k,v in read(folder/"observed.json").items()}


def last(c,t):
    return c[max((x for x in c if x<=t),default=None)] if min(c)<=t else [0,0,0]


def similarity(a,b,t):
    # Only public squad and actions scheduled through t. Never use final duration.
    def features(p):
        return {(i,e["op"],e.get("value",e.get("name")),tuple(e.get("pos",[])),
                 e.get("facing"),round(e["t"]/3)) for i,e in enumerate(p["events"]) if e["t"]<=t}
    return (a["contract"]!=b["contract"],len(set(a["loadout"].items())^set(b["loadout"].items())),
            len(features(a)^features(b)))


def predict(dev, plans, name, plan, t):
    others = sorted(k for k in dev if k!=name)
    near = min(others,key=lambda k:similarity(plan,plans[k],t))
    rows = [last(dev[k],t) for k in others]
    return {"median":[median(x) for x in zip(*rows)],"neighbor":last(dev[near],t),
            "mean":[mean(x) for x in zip(*rows)]}


def aggregate(rows):
    def scores(data):
        return dict(n=len(data),kill_mae=avg(abs(x[0]-y[0]) for x,y in data),
                    dp_mae=avg(abs(x[1]-y[1]) for x,y in data),
                    slots=avg(int(x[2]==y[2]) for x,y in data))
    def band(lo,hi):
        by = {k:scores([(x,y) for t,x,y in v if lo<=t<hi]) for k,v in rows.items()}
        full = scores([(x,y) for v in rows.values() for t,x,y in v if lo<=t<hi])
        macro = {f:avg(v[f] for v in by.values() if v["n"]) for f in full if f!="n"}
        return dict(micro=full,macro=macro,trials=sum(bool(v["n"]) for v in by.values()),by=by)
    return {"all":band(0,math.inf),**{str(a):band(a,b) for a,b in zip(BANDS,(*BANDS[1:],math.inf))}}


def pairs(rows, landmarks=(160,150,140,120,110,105,100,95,90,80,70,60,50,40)):
    # One vote per pair at latest shared landmark with fresh samples. Avoid
    # extrapolating failed runs. Tied predictions earn zero, real ties excluded.
    votes=[]
    for a,b in combinations(rows,2):
        for target in landmarks:
            if not rows[a] or not rows[b]:
                break
            values=[min(rows[k], key=lambda x:abs(x[0]-target)) for k in (a,b)]
            if max(abs(x[0]-target) for x in values)>1.0 or abs(values[0][0]-values[1][0])>0.5:
                continue
            d,p=(values[0][i][0]-values[1][i][0] for i in (1,2))
            votes.append(dict(pair=[a,b],times=[v[0] for v in values],observed=d,predicted=p,
                              correct=int(d*p>0) if d else None))
            break
    return dict(**summary(v["correct"] for v in votes if v["correct"] is not None),votes=votes)


def movie(label,r):
    frames={f["t"]:f for f in r["frames"]}
    ks=[e for e in r["log"] if e["event"]=="kill" and e["id"]<57]
    timeline=[]
    with (VIDEO/"kill_timelines_comparison.csv").open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            trans=row["transition"]
            if row["trial"].removesuffix("b")!=label or "->" not in trans or "侵入" in row["note"]:
                continue
            a,b=map(int,trans.split("/")[0].split("->"))
            for i in range(a,b):
                e=ks[i] if i<len(ks) else None
                expected="印字" if i==0 else "ウァン" if 3<=i<=5 else None
                timeline.append(dict(k=i+1,obs=float(row["est_game_t"]),pred=e and e["t"],
                                     cause=e and e["source"],hypothesis=expected))
    stamps=[e["t"] for e in r["stage_events"] if e["op"]=="stamp"]
    obs=[e["est_game_t"] for e in read(VIDEO/"observed_events.json")
         if e["trial"]==label and e["event_type"]=="print_activation"]
    presence=[(t,n,val,int(n in frames[t]["units"])) for t,n,val in PRESENCE.get(label,[])]
    pos=[]
    if label=="E05":
        enemies=[v for v in frames[115]["enemies"].values() if v["name"]=="挟潮・来" and not v["hidden"]]
        if enemies:
            front=min(enemies,key=lambda e:e["pos"][0])
            pos.append(math.dist(front["pos"],(5.1,3)))
    cause=r["metrics"]["cause"]
    return dict(timeline=timeline,stamp_errors=[abs(a-b) for a,b in zip(stamps,obs)],
                presence=presence,position_errors=pos,expected_leak=LEAK.get(label),predicted_leak=cause,
                wall=[e for e in r["stage_events"] if "wall" in e["op"] and tuple(e.get("pos",()))==(6,0)],
                surfaces=[e for e in r["stage_events"] if e["op"]=="surface" and e["t"]>=140])


def movies(data):
    events=[e for m in data for e in m["timeline"]]
    leaks=[m for m in data if m["expected_leak"] is not None]
    return dict(observed=len(events),event_mae=summary(abs(e["obs"]-e["pred"]) for e in events if e["pred"] is not None),
                first8=summary(abs(e["obs"]-e["pred"]) for e in events if e["pred"] is not None and e["k"]<=8),
                inferred_cause=summary(int(e["cause"]==e["hypothesis"]) for e in events if e["hypothesis"]),
                stamp_mae=summary(x for m in data for x in m["stamp_errors"]),
                presence=summary(int(a==b) for m in data for _,_,a,b in m["presence"]),
                position_mae=summary(x for m in data for x in m["position_errors"]),
                leak_mae=summary(abs(m["expected_leak"]-m["predicted_leak"]["t"]) for m in leaks if m["predicted_leak"]),
                leak_mae_revised=summary(abs((156.0 if m["expected_leak"]==LEAK["water8"] else m["expected_leak"])-m["predicted_leak"]["t"]) for m in leaks if m["predicted_leak"]),
                fish=summary(int(bool(m["predicted_leak"]) and m["predicted_leak"]["name"]=="浪裏玄跳") for m in leaks))


def evaluate(split,old):
    if split=="holdout":
        from g25_freeze import verify
        verify()
    if old:
        sys.path.insert(0,str(ROOT/"g25_old"))
    from battle import simulate
    folder=DEV if split=="development" else DATA/split
    actual=observations(folder)
    dev=observations(DEV)
    plans={k:read(DEV/f"{k}.json") for k in dev}
    rows={k:{} for k in ("battle","median","neighbor","mean","strict_prefix")}
    results={}
    for k,c in actual.items():
        plan=read(folder/f"{k}.json")
        end=max(max(c),plan["events"][-1]["t"])
        strict=simulate(plan,end,samples=c)
        times=set(c)
        if split=="development":
            times.update(x[0] for x in PRESENCE.get(k,[]))
        r=simulate(plan,max(180,end),True,times)
        frames={f["t"]:f for f in r["frames"]}
        assert times<=frames.keys(), (k,r["errors"][:2])
        for group in rows.values():
            group[k]=[]
        stop=min([x["t"] for x in strict["errors"]]+[end+1])
        for t,x in sorted(c.items()):
            y=[frames[t][f] for f in FIELDS]
            for name,values in dict(battle=y,**predict(dev,plans,k,plan,t)).items():
                rows[name][k].append((t,x,values))
        for f in strict["frames"]:
            if f["t"] in c and f["t"]<stop:
                rows["strict_prefix"][k].append((f["t"],c[f["t"]],[f[field] for field in FIELDS]))
        start=time.perf_counter()
        simulate(plan,165,True)
        results[k]=dict(seconds165=time.perf_counter()-start,valid=strict["valid"],strict_outcome=strict.get("outcome",strict["status"]),
                        end=end,first_error=strict["errors"][:1],first_invasion=r["metrics"]["cause"],
                        diagnosis_errors=r["errors"],movie=movie(k,r) if split=="development" else {})
    report=dict(split=split,engine="old" if old else "new",trials=results,
                valid=summary(int(r["valid"]) for r in results.values()),
                speed=summary(r["seconds165"] for r in results.values()),
                metrics={k:aggregate(v) for k,v in rows.items()},ranking={k:pairs(v) for k,v in rows.items()},
                landmarks={t:{k:pairs(v,(t,)) for k,v in rows.items()} for t in (60,95,100,105,120,140)},
                video=movies([v["movie"] for v in results.values()] if split=="development" else []),rows=rows)
    save(split+"_"+report["engine"]+".json",report)
    print(split,report["engine"],report["valid"],report["speed"])
    for k,m in report["metrics"].items():
        votes=report["ranking"][k]
        print(k,m["all"]["micro"],m["140"]["micro"]["slots"],votes["n"],votes["mean"])
    print(report["video"])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("split",choices=["development","validation","holdout"])
    p.add_argument("--old",action="store_true")
    args=p.parse_args()
    evaluate(args.split,args.old)

