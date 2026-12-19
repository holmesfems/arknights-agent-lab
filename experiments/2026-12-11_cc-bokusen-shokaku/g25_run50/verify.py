"""Run from the experiment root with python -B -X utf8 g25_run50/verify.py."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import mean

from engine import HERE, Run50


def read(filename):
    return json.loads((HERE/filename).read_text(encoding="utf8"))


def experiment(plan, observations, *, seed=0, hz=10, diagnostic=False, changes=None):
    trial=Run50(dict(plan,seed=seed),diagnostic)
    for key,value in (changes or {}).items():
        setattr(trial,key,value)
    r=trial.run(330,observations,hz)
    by_time={f["t"]:f for f in r["frames"]}
    rows=[]
    for t,observed in observations.items():
        if t in by_time:
            frame=by_time[t]
            predicted=[frame[x] for x in ("kills","dp","slots")]
            rows.append([t,observed,predicted])
    summary=dict(seed=seed,hz=hz,outcome=r["outcome"],end=trial.t,finish=r["finish"],
                 kills=trial.kills,life=trial.life,first_leak=trial.leaks[:1],
                 errors=r["errors"],complete=r["complete"],observations=len(rows),
                 actions_due=sum(e["t"]<=trial.t for e in plan["events"]))
    if rows:
        summary["mae"]=[round(mean(abs(a[i]-b[i]) for _,a,b in rows),3) for i in range(3)]
    if diagnostic:
        summary.update(leaks=trial.leaks,deaths=trial.deaths,diagnostic=True)
    return summary,rows


def main():
    p=read("plan.json")
    observations={t:values for t,_,*values in read("observed.json")["observations"]}
    entries=[experiment(p,observations,seed=i) for i in range(64)]
    counts=Counter(x["outcome"] for x,_ in entries)
    variants={name:experiment(p,observations,**kw)[0] for name,kw in {
        "unblockable":dict(changes=dict(soldier_block=False)),
        "wait_for_extra_fish":dict(changes=dict(wait_for_extra_fish=True)),
        "instant_attack":dict(changes=dict(first_interval=0)),
        "all_route_origins":dict(changes=dict(red_gate=False)),
        **{f"{h}Hz":dict(hz=h) for h in (5,20,30)}
    }.items()}
    diag,rows=experiment(p,observations,diagnostic=True)
    inputs=[HERE/x for x in ("plan.json","observed.json","engine.py","verify.py")]
    inputs+=[p for p in HERE.parent.glob("battle*") if p.suffix in (".py",".json")]
    result=dict(sha256={str(x.relative_to(HERE.parent).as_posix()):
                hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted(inputs)},
                trials=len(entries),outcomes=counts,victories=counts["VICTORY"],
                strict=[s for s,_ in entries],variants=variants,diagnostic_only=diag,
                layout=["t","observed[kills,dp,slots]","predicted[kills,dp,slots]"],
                strict_seed0=entries[0][1],diagnostic_seed0=rows)
    (HERE/"results.json").write_text(json.dumps(result,ensure_ascii=False,indent=1)+"\n",encoding="utf8")
    print(counts,entries[0][0],variants,diag)


if __name__=="__main__":
    main()
