"""Measure replay residuals against observed onsets and input times."""
import sys
sys.path.insert(0,"g28/motion")
from ready_replay import *
from mantra_phase import pulses,collect,slots,summary,simulate


def clock_errors(key,row):
    inputs=[json.loads(s) for s in (panel.FILM/key/"index.jsonl").read_text("utf-8-sig").splitlines()]
    plan_rows=[x for x in row["conditional"]["skills"] if x["event"]=="skill_ready"]
    out=[]
    for j,x in enumerate(plan_rows):
        events=[(i,r) for i,r in enumerate(inputs) if r.get("op")=="skill" and r.get("condition")=={"skill_ready":True}]
        if j>=len(events):raise ValueError(key)
        i,r=events[j]
        if abs(inputs[i-1]["game_t"]+.11-x["requested"])>.001:raise ValueError((key,x,r))
        if not r["waited"]:continue
        # Reconcile only gauge resets between the preceding skill/deploy and this press.
        # Match deployment via the actual chart, not a stage-specific time.
        plan=json.loads((panel.FILM/key/"plan.json").read_text("utf-8-sig"))
        step=next(s for s in plan["steps"] if s["id"]==r["id"])
        earlier=[s for s in plan["steps"] if s.get("op")=="skill" and (s.get("x"),s.get("y"))==(step["x"],step["y"])]
        prev=[s["id"] for s in earlier[:earlier.index(step)]]
        prior=next((z for z in reversed(inputs[:i]) if z["id"] in prev),None)
        if not prior:
            prior=next((z for z in reversed(inputs[:i]) if z.get("op")=="deploy"),None)
        if prior is None:continue
        jump=sum(b["gauge_s"]-a["game_t"] for a,b in zip(inputs,inputs[1:i]) if "gauge_s" in b and a["game_t"]>=prior["game_t"])
        out.append(dict(name=x["name"],recorded=r["game_t"],predicted=x["t"],anchor=prior["id"],
                        shift=round(jump,4),error=round(30*(x["t"]-r["game_t"]),3),
                        residual=round(30*(x["t"]-r["game_t"]+jump),3)))
    return out


def optical(p,marks,end):
    r=simulate(p,end,"direct-closure")
    if r["errors"]:raise ValueError(r["errors"])
    log=[x for x in r["log"] if x.get("name")==f.battle.MANTRA]
    start=next(x["t"] for x in log if x["event"]=="skill")
    pred=slots(sorted({x["t"] for x in log if x["event"]=="launch" and x["t"]>=start}),start,1.6)
    obs=slots([t for t,i in marks if start<=t<end],start,1.6)
    err=[round(30*(pred[j]-obs[j]),3) for j in sorted(pred.keys() & obs.keys())]
    return dict(start=start,predicted=pred,observed=obs,error=err,missing=sorted(obs.keys()-pred.keys()),extra=sorted(pred.keys()-obs.keys()))


def main(root,folder):
    data=json.loads((folder/"ready_results.json").read_text("utf8"))
    for group in ("development","validation","holdout"):
        rows=[v for v in data.values() if v["group"]==group]
        print(group,sum(v["common"] for v in rows),[(sum(v[m]["valid"] for v in rows),
              sum(len(v[m]["samples"]) for v in rows),
              [sum(v["scores"][i][j] for v in rows) for j in range(3)]) for i,m in enumerate(("fixed","conditional"))])
    diagnostics={}
    for k in ("A05","C01","F01","D02","D03","G01"):
        path=root/("m-"+k+".json")
        if not path.exists():path.write_text(json.dumps(collect(k)),"utf8")
        marks=pulses(json.loads(path.read_text("utf8")))
        p=json.loads((folder/(k+"-ready.json")).read_text("utf8"))
        diag=diagnostics[k]=dict(optical=optical(p,marks,113.55))
        if data[k]["policy"]=="selected":
            diag["waits"]=clock_errors(k,data[k])
            print(k,diag["waits"])
    for keys in [("A05","C01","F01"),("D02","D03","G01")]:
        err=[x for k in keys for x in diagnostics[k]["optical"]["error"]]
        print(keys,len(err),summary(err))
    (folder/"ready_optical.json").write_text(json.dumps(diagnostics,ensure_ascii=False,indent=1),"utf8")


if __name__=="__main__":main(Path(sys.argv[1]),Path(sys.argv[2]))

