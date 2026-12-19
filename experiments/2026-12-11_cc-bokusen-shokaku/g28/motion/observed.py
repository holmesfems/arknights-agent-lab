"""Sparse HUD and visual marker audit. No timing data enters the engine."""
from motion_clock import recording
from viewer import f, panel, simulate, traces, Path, json, sys
from statistics import median
from math import ceil

def compare(k,stop,enabled):
    folder=panel.FILM/f"G3A0{k}"
    rows=[json.loads(s) for s in (folder/"index.jsonl").read_text("utf-8-sig").splitlines()]
    r=simulate(f.build(k),stop,enabled)
    log=r["log"]
    kills=[e["t"] for e in log if e["event"]=="kill" and e["id"]<len(f.battle.DATA["spawns"])]
    checks={}
    for a in rows:
        if a["game_t"]<=r["frames"][-1]["as_of"] and a.get("enemies") and a["enemies"][1]==57:
            checks[a["game_t"]]=a["enemies"][0]
    diff=[(t,n,sum(x<=t+1e-6 for x in kills)) for t,n in sorted(checks.items())]
    errors=[abs(n-p) for t,n,p in diff]
    bounds=[]
    for i,x in enumerate(kills,1):
        lo=max((t for t,n in checks.items() if n<i),default=None)
        hi=min((t for t,n in checks.items() if n>=i),default=None)
        if lo is not None and hi is not None and lo<=hi:
            bounds.append([i,lo,hi,x,round(max(lo-x,x-hi,0)*30,2)])
    m=r["metrics"] or r["partial_metrics"]
    result=dict(status=r["status"],errors=r["errors"][:1],end=r["frames"][-1]["as_of"],
        kills=m["kills"],leaks=m["leaks"],alive=m["alive"],life=m["life"],
        checks=len(diff),mae=sum(errors)/len(errors),first=next((d for d in diff if d[1]!=d[2]),None),
        kill_bounds=bounds,counts={n:v.get("attacks",0) for n,v in m["operators"].items()},
        trag_hits=[e for e in log if e["event"]=="hit" and e.get("target")=="トラゴーディア"])
    if k!=5:return result
    clock={i:t for t,i,_ in recording(panel,"G3A05")}
    names=dict(Ines="イネス",Closure="クロージャ",Wang="ウァン",Magallan="マゼラン",Mantra="マントラ")
    shots=traces(log) if enabled else [dict(start=e["t"],launch=e["launch"],end=e["impact"],to=i,
        **{"from":e["name"]}) for e in log if e["event"]=="attack" for i in e["targets"]]
    pairs=[]
    for a in json.loads(Path("g28/ranged/measure.json").read_text("utf8")):
        key=a["label"].split()[0]
        if key not in names or a["run"]!=5:continue
        t=clock.get(a["start"])
        if t is None:continue
        group=[s for s in shots if s["from"]==names[key] and abs(s["launch"]-t)<=.5 and s["end"]<1e8]
        if not group:continue
        nearest=min(group,key=lambda s:abs(s["launch"]-t))
        group=sorted([s for s in group if s["launch"]==nearest["launch"]],key=lambda s:s["end"])
        shot=group[-1 if "far" in a["label"] else 0]
        end=t+a["video_frames"]/30
        hit=any(e["event"]=="hit" and e.get("source")==names[key] and e.get("target")==shot["to"] and abs(e["t"]-shot["end"])<.034 for e in log)
        pairs.append(dict(label=a["label"],observed=t,target=shot["to"],hit=hit,
            launch=round(30*(shot["launch"]-t),2),impact=round(30*(shot["end"]-end),2),
            flight=round(30*(shot["end"]-shot["launch"])-a["video_frames"],2)))
    result["proxies"]=pairs
    for key in ("launch","impact","flight"):
        v=sorted(abs(p[key]) for p in pairs if p["hit"])
        if v:result[key]=[len(v),median(v),v[ceil(.9*len(v))-1]]
    return result
if __name__=="__main__":
    data={mode:[compare(k,t,False if mode=="old" else mode) for k,t in [(3,113.55),(4,113.55),(5,117.99),(6,119.55)]] for mode in ("old","new","3d","release","direct-writer","direct-retry")}
    Path(sys.argv[1]).write_text(json.dumps(data,ensure_ascii=False,indent=1),"utf8")


