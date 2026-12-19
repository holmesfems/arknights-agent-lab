"""Aggregate frozen G3 partial replays and report shot coverage separately."""
from collections import Counter
from statistics import median
from math import ceil
import sys,json
from pathlib import Path

def read(p):
    return json.loads(Path(p).read_text("utf-8-sig"))

def distribution(values):
    xs=sorted(abs(x) for x in values)
    if not xs:return dict(n=0)
    return dict(n=len(xs),median=median(xs),p90=xs[ceil(.9*len(xs))-1],mean=sum(xs)/len(xs))

def score(inputs,results,keys):
    modes=list(results)
    pairs={}
    for k in keys:
        rows=[{p[0]:p[1:] for p in results[m][k]["samples"]} for m in modes]
        common=sorted(set.intersection(*(set(x) for x in rows)))
        for t in common:
            obs=rows[0][t][0]
            assert all(x[t][0]==obs for x in rows)
        pairs[k]=[[[abs(p-q) for p,q in zip(*x[t])] for t in common] for x in rows]
    out={}
    for i,m in enumerate(modes):
        trials=[results[m][k] for k in keys]
        samples=[v for k in keys for v in pairs[k][i]]
        err=[[sum(v[j] for v in pairs[k][i])-sum(v[j] for v in pairs[k][0]) for k in keys] for j in range(3)]
        out[m]=dict(n=len(keys),valid=sum(r["valid"] for r in trials),
            errors=dict(Counter(r["errors"][0]["reason"] for r in trials if r["errors"])),
            reached={str(t):sum(inputs[k]["end"]>=t and results[m][k]["end"]>=t for k in keys)
                     for t in (26,60,90,100)},
            terminal=dict(Counter(r["outcome"] for r in trials)),
            seconds=median(r["seconds"] for r in trials),
            paired=len(samples),abs_sums=[sum(v) for v in zip(*samples)],
            changes=[[sum(x<0 for x in a),sum(x==0 for x in a),sum(x>0 for x in a)] for a in err])
    return out

def summarize(inputs,results,visual):
    keys=list(next(iter(results.values())))
    assert all(set(rows)==set(keys) for rows in results.values())
    prior={"G3A65","G3A89","G3A104","G3A115","G3A116"}
    clean=[k for k in keys if k not in prior]
    full=[k for k in clean if inputs[k]["reason"]=="trago_again"]
    groups={"all":keys,"less_prior":clean,"complete":full}
    for k in full:
        actions=inputs[k]["plan"]["events"]
        face=next(e["facing"] for e in actions if e.get("name")=="マゼラン")
        n=sum(e.get("value")=="ResetCenter" for e in actions)
        groups.setdefault(f"reset{n}_{face}",[]).append(k)
    out={label:score(inputs,results,ks) for label,ks in groups.items() if ks}
    out["visual"]={}
    for m in results:
        cases=[v["models"][m] for v in visual.values() if "models" in v]
        out["visual"][m]=dict(n=len(cases),observed=sum(sum(c["observed"]) for c in cases),
            predicted=sum(len(c["attacks"]) for c in cases),
            exact=sum(sum(c["observed"])==len(c["attacks"]) for c in cases),
            bursts=sum(c["counts"]==c["observed"] for c in cases),
            launch=distribution([v for c in cases for v in c["frame_error"]]),
            intervals=distribution([v for c in cases for v in c["interval_error"]]))
    return out

if __name__=="__main__":
    prefix=sys.argv[1]
    out=summarize(read(sys.argv[2]),{m:read(prefix+m+".json") for m in read(sys.argv[3])["modes"]},read(sys.argv[4]))
    Path(sys.argv[5]).write_text(json.dumps(out,ensure_ascii=False,indent=1),"utf8")
    for group,models in out.items():
        print(group,[(m,r["n"],r["valid"],r["paired"],r["abs_sums"])for m,r in models.items()] if group!="visual" else models)

