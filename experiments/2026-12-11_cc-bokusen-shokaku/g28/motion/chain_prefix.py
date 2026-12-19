"""Observe the 12th and 13th counter changes before S3. No extrapolation after a pause."""
from chain_display import FILMS,MODES,window,simulate,conditional,f,np,counted,dump,sys,Path
from viewer import panel
import json

def actions(k):
    return [json.loads(s) for s in (panel.FILM/k/"index.jsonl").read_text("utf-8-sig").splitlines()]

def collect(k):
    rows=actions(k)
    start=next(i for i,x in enumerate(rows) if x["id"]=="to107")
    end=next(i for i,x in enumerate(rows) if x["id"]=="to_trago")
    series=[]
    for i in range(start,end):
        if rows[i+1]["game_t"]-rows[i]["game_t"]>=.5:
            series.extend(window(k,rows[i]["id"],lambda im:None))
    return series

def digit(d):
    return d[:,14:].min(2).astype(float)

def templates(rows):
    # D02 manually checked 10, 11, 12 and 13. Frame 5401 already reads 11.
    lookup={i:digit(d) for _,i,d,_ in rows}
    return np.stack([np.median([lookup[i] for i in range(a,b)],axis=0)
                     for a,b in ((5400,5401),(5408,5422),(5449,5484),(5556,5560))])

def detect(rows,refs):
    labels=[int(np.abs(refs-digit(x[2])).mean(axis=(1,2)).argmin())+10 for x in rows]
    if labels!=sorted(labels):raise ValueError("ambiguous digits")
    edges={}
    for j in range(3,len(rows)-2):
        n=labels[j]
        if n in (12,13) and labels[j-3:j+3]==[n-1]*3+[n]*3 and rows[j+2][1]-rows[j-3][1]==5:
            edges[n]=rows[j][:2]
    return edges

def audit():
    ref=templates(collect("D02"))
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    out={}
    for k in FILMS:
        rows=collect(k)
        edges=detect(rows,ref)
        p=conditional(f.plan_for(paths[k],k),k,"not_before")
        act=next(x for x in actions(k) if x["id"]=="trago_again")
        actual=act["enemies"][0]
        if max(edges)!=actual:raise ValueError((k,edges,actual))
        rec=out[k]=dict(edges=edges,cut=act["game_t"],prior=actual,models={})
        for m in MODES:
            r=simulate(p,106,"direct-"+m)
            if r["errors"]:raise ValueError(r["errors"])
            kills=counted(r["log"])
            rec["models"][m]=dict(kills=kills[11:13],prior=sum(e["t"]<act["game_t"] for e in kills),
                errors={n:round(30*(kills[n-1]["t"]-t),3) for n,(t,i) in edges.items() if n<=len(kills)})
        print(k,edges,flush=True)
    return out

if __name__=="__main__":dump(Path(sys.argv[1]),audit())
