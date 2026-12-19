"""Compare video timing to matched releases, impacts and flight lengths at 30 Hz."""
import sys
sys.path.insert(0,"g28/motion")
from closure_validation import scan, f, Path, json, panel, np
from closure_clock import recording, match
from modes import configure


MODES=("direct-mantra","flat-closure","direct-closure")


def clock(k,folder):
    if k.startswith("G3"):
        return {i:t for t,i,_ in recording(panel,k)}
    p=folder/f"markers-{k}.json"
    if not p.exists():p.write_text(json.dumps(scan(k)),"utf8")
    return {i:t for t,i,_ in json.loads(p.read_text("utf8"))}


def launches(plan,mode):
    class Trial(f.Base):trace_motion=True
    configure(Trial,"direct-closure" if mode=="flat-closure" else mode)
    if mode=="flat-closure":Trial.motion_3d=False
    result=Trial(plan,False).run(68,[],30)
    if result["errors"]:raise ValueError(result["errors"][0])
    out=[]
    for x in result["log"]:
        if x.get("name")!=f.battle.CLOSURE:continue
        if x["event"]=="launch":
            out.append(dict(t=x["t"],target=x["target"],origin=x["pos"],destination=x["destination"]))
        elif x["event"] in ("impact","miss"):
            shot=next((s for s in out if "event" not in s and s["target"]==x["target"]),None)
            if shot:shot.update(event=x["event"],end=x["t"])
    return out


def errors(obs,shot):
    release=30*(shot["t"]-obs["t"])
    metrics=dict(release=release)
    if shot.get("event")!="impact" or obs["lo"] is None:return metrics
    impact=[30*(shot["end"]-obs[key]) for key in ("hi","lo")]
    metrics.update(impact=sum(impact)/2,flight=sum(impact)/2-release,
                   impact_bounds=impact,flight_bounds=[v-release for v in impact])
    return metrics


def compare(k,labels,folder):
    times=clock(k,folder)
    rows=[]
    for i,a,b,kind in labels:
        lo=hi=None
        if a is not None:
            lo,hi=times[i+a],times[i+b]
            if abs(30*(hi-times[i])-b)>1:raise ValueError((k,i,"clock gap"))
        rows.append(dict(t=times[i],image=i,kind=kind,lo=lo,hi=hi))
    plan=f.build(int(k[-1])) if k.startswith("G3") else f.plan_for(f.PANELS["holdout"],k)
    for mode in MODES:
        shots=launches(plan,mode)
        match(rows,shots,mode)
        for row in rows:
            if mode not in row:continue
            s=next(x for x in shots if x["t"]==row[mode]["t"])
            row[mode]=dict(**s,errors=errors(row,s))
    return rows


def stats(rows):
    hits=[r for r in rows if all("impact" in r.get(m,{}).get("errors",{}) for m in MODES)]
    if not hits:return dict(n=0)
    return dict(n=len(hits),**{m:{metric:np.percentile(
        [abs(r[m]["errors"][metric]) for r in hits],[50,90]).round(3).tolist()
        for metric in ("release","impact","flight")} for m in MODES})


def main(folder):
    folder.mkdir(parents=True,exist_ok=True)
    labels=json.loads(Path(__file__).with_suffix(".json").read_text("utf8"))["films"]
    data={k:compare(k,labels[k],folder) for k in labels}
    all_rows=[r for rows in data.values() for r in rows]
    holdout=[r for k,rows in data.items() if not k.startswith("G3") for r in rows]
    report=dict(all=stats(all_rows),holdout=stats(holdout),
                spark=stats([r for r in all_rows if r["kind"]=="spark"]),
                holdout_spark=stats([r for r in holdout if r["kind"]=="spark"]))
    print(json.dumps(report,indent=1))
    (folder/"flight_results.json").write_text(json.dumps(dict(stats=report,films=data),indent=1),"utf8")


if __name__=="__main__":main(Path(sys.argv[1]))

