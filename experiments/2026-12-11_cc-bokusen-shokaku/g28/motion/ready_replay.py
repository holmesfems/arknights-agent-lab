"""Replay selected-unit skill conditions without altering recorded plans or SP."""
import json,sys
from pathlib import Path
sys.path.insert(0,"g28/motion")
from viewer import f,panel
from modes import configure


def convert(plan,rows,steps,policy="selected"):
    if policy not in ("selected","not_before"):raise ValueError(policy)
    by_id={x["id"]:x for x in steps if "id" in x}
    waits={}
    for prev,row in zip(rows,rows[1:]):
        if row.get("op")!="skill" or row.get("condition")!={"skill_ready":True}:continue
        step=by_id.get(row["id"],{})
        if step.get("op")!="skill" or step.get("legacy_ready_wait"):continue
        ms=step.get("wait_ready_ms",2000)
        if ms<=0:continue
        # play.select_unit runs for .11 game seconds before checking readiness.
        # do_skill sets wall timeout to ms/1000/.2 + 3 at 0.2x.
        start=round(prev["game_t"]+.11,7)
        limit=round(ms/1000+3*.2,7)
        waits.setdefault(row["game_t"],[]).append((start,limit))
    events=[]
    for original in plan["events"]:
        a=dict(original)
        if a["op"]=="skill" and a["t"] in waits:
            if len(waits[a["t"]])!=1:raise ValueError("ambiguous skill input")
            start,budget=waits.pop(a["t"])[0]
            if policy=="not_before":
                # Recorded press is the lower bound. Never extend the original deadline.
                budget=round(start+budget-a["t"],7)
                if budget<0:raise ValueError("recorded press exceeds wait budget")
                start=a["t"]
            a.update(t=start,ready_timeout=budget)
        if events and a["t"]<events[-1]["t"]:raise ValueError("wait crosses previous action")
        events.append(a)
    return dict(plan,events=events)


def conditional(plan,key,policy="selected"):
    folder=panel.FILM/key
    rows=[json.loads(s) for s in (folder/"index.jsonl").read_text("utf-8-sig").splitlines()]
    steps=json.loads((folder/"plan.json").read_text("utf-8-sig"))["steps"]
    return convert(plan,rows,steps,policy)


def trial(plan,mode,end,obs):
    class Trial(f.Base):trace_motion=True
    b=configure(Trial,mode)(plan,False)
    r=b.run(end,sorted(obs),30)
    frames={s["t"]:[s["kills"],s["dp"],s["slots"]] for s in r["frames"] if s["t"] in obs and s["t"]<b.t}
    return dict(end=b.t,outcome=r["outcome"],valid=r["valid"],error=r["errors"][:1],
                skills=[x for x in r["log"] if x["event"] in ("skill_ready","skill","sp_shortfall")],
                samples=frames)


def audit(folder,mode,policy="selected"):
    folder.mkdir(exist_ok=True,parents=True)
    result={}
    for group,path in f.PANELS.items():
        for k,obs in f.ev.observations(path).items():
            if not (panel.FILM/k/"plan.json").exists():continue
            p=f.plan_for(path,k)
            q=conditional(p,k,policy)
            if q==p:continue
            end=max(max(obs),p["events"][-1]["t"])
            # Censor at the original observation horizon, even during a wait.
            old,new=[trial(plan,mode,end,obs) for plan in (p,q)]
            common=sorted(old["samples"].keys() & new["samples"].keys())
            scores=[[sum(abs(run["samples"][t][j]-obs[t][j]) for t in common if obs[t][j] is not None)
                     for j in range(3)] for run in (old,new)]
            result[k]=dict(group=group,policy=policy,mode=mode,fixed=old,conditional=new,common=len(common),scores=scores)
            print(k,[(r["outcome"],round(r["end"],3),len(r["samples"])) for r in (old,new)],scores,flush=True)
            (folder/(k+"-ready.json")).write_text(json.dumps(q,ensure_ascii=False,indent=1),"utf8")
    (folder/"ready_results.json").write_text(json.dumps(result,ensure_ascii=False,indent=1),"utf8")


if __name__=="__main__":audit(Path(sys.argv[1]),*sys.argv[2:])

