"""Reproduce common-prefix scores across the opening experiment."""
from opening_order import MODES,read,Path,sys,dump
from archive_g3 import replay
from archive_scores import score
from joint_error import compare

def evaluate(d):
    data=read(d/"g3-131-inputs.json")
    models=[m[7:] for m in MODES]
    runs={}
    for m in models:
        path=d/(("g3-131b-direct-" if m in ("tile","local-expose") else "g3-132-")+m+".json")
        if not path.exists():dump(path,replay(data,"direct-"+m))
        runs[m]=read(path)
    keys=[k for k in runs["tile"] if data[k]["reason"]=="trago_again" and int(k[3:]) not in (65,89,104,115,116)]
    scores=score(data,runs,keys)
    rows=compare([d/(m+"-prefix.json") for m in models])
    out={}
    for i,m in enumerate(models,1):
        b=read(d/(m+"-benchmark.json"))
        trials=[x["trial"] for z in b.values() for x in z["charts"].values()]
        full=[sum(round(z["metrics"]["n"]*z["metrics"][k]) for z in b.values())
              for k in ("kill_mae","dp_mae","slots")]
        common=[sum(x["errors"][i] for x in rows if x["metric"]==j) for j in ("kills","dp","slots")]
        out[m]=dict(g3=scores[m],full=full,valid=sum(t["valid"] for t in trials),
                    common=common,n=sum(x["n"] for x in rows if x["metric"]=="kills"))
        print(m,scores[m]["paired"],scores[m]["valid"],scores[m]["abs_sums"],out[m]["n"],common,out[m]["valid"],full)
    return dict(models=out,charts=rows)

if __name__=="__main__":
    dump(Path(sys.argv[2]),evaluate(Path(sys.argv[1])))

