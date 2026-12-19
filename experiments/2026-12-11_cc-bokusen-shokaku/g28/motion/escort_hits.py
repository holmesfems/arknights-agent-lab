"""Compare consecutive S3 impacts, with explicit missing detections."""
import sys
sys.path.insert(0,"g28/motion")
from escort_motion import window,cv,np,Path,json,f,conditional,simulate,project
from cage_window import assess,predict

def violet(im):
    b,g,r=im[360:470,680:1100].astype(np.int16).transpose(2,0,1)
    yy,xx=np.where((b>195)&(b-r>30)&(b-g>65)&(r>95))
    return len(xx),float(np.median(xx)+680) if len(xx) else None


def detect(rows,center):
    for (t,i,_,(n,x)),(u,j,_,(m,y)) in zip(rows,rows[1:]):
        if abs(t-center)<.25 and abs(u-center)<.25 and j==i+1 and min(n,m)>2000:
            return [t,i,(x+y)/2]
    return None


def measure(k):
    rows=window(k,"drone",violet)+window(k,"wave2a",violet)
    return [detect(rows,t) for t in (113.5,115.1,116.7)]


def compare(plan,mode,marks,cage):
    r=simulate(plan,120,mode)
    log=r["log"]
    names={x["id"]:x["name"] for x in log if x["event"]=="spawn"}
    hits=[x for x in log if x["event"]=="impact" and x.get("name")==f.battle.TRAG]
    result=[]
    for t,mark in zip((113.5,115.1,116.7),marks):
        # Preserve mismatches: no search across adjacent attack cycles.
        xs=[x for x in hits if abs(x["t"]-t)<.8]
        if len(xs)!=1 or mark is None:
            result.append(None)
            continue
        x=xs[0]
        result.append(dict(t=x["t"],target=x["target"],name=names[x["target"]],pos=x["pos"],
                           dx=project(x["pos"])-mark[2],frames=30*(x["t"]-mark[0])))
    edges=predict(log,cage["start"][0],cage["end"][0])
    return dict(impacts=result,cage=assess(cage,edges),errors=r["errors"])


if __name__=="__main__":
    path=Path(sys.argv[1])
    cages=json.loads(Path(__file__).with_name("cage_v2.json").read_text("utf8"))
    if path.exists():
        marks=json.loads(path.read_text("utf8"))
    else:
        marks={k:measure(k) for k in cages}
        path.write_text(json.dumps(marks,indent=1),"utf8")
    plans={k:conditional(f.plan_for(p,k),k,"not_before") for p in f.PANELS.values()
           for k in f.ev.observations(p) if k in marks}
    out={}
    for mode in sys.argv[3:]:
        out[mode]=rows={k:compare(plans[k],mode,v,cages[k]) for k,v in marks.items()}
        print(mode,sum(not r["errors"] for r in rows.values()),flush=True)
        for i in range(3):
            a=[v["impacts"][i] for v in rows.values() if v["impacts"][i]]
            print(i,len(a),*[np.percentile(np.abs([x[key] for x in a]),[50,90]).round(2)
                             for key in ("dx","frames") if a],flush=True)
        print("cage",[sum(len(r["cage"])>i and abs(r["cage"][i])<=5 for r in rows.values()) for i in range(3)])
    Path(sys.argv[2]).write_text(json.dumps(out,ensure_ascii=False,indent=1),"utf8")
