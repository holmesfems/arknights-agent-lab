"""Measure track error for the trailing soldier of the first pair from the side lane."""
import sys
sys.path.insert(0,"g28/motion")
from escort_motion import cv,np,Path,json,f,conditional,H,observe
from modes import configure
from battle_stage import SOLDIER

def trial(plan,mode,row):
    b=configure(type("Trial",(f.Base,),{"trace_motion":True}),mode)(plan,False)
    r=b.run(117,[110.3,111.3],30)
    pair=[e["id"] for e in r["log"] if e["event"]=="spawn" and e["name"]==SOLDIER
          and tuple(e["pos"])==(9,4) and 100<=e["t"]<102]
    if len(pair)!=2:
        raise ValueError(pair)
    actor=pair[-1]
    hits=[x for x in r["log"] if x["event"]=="nerve" and x["id"]==actor]
    seq=[p for p in row["points"] if p[4]>.6 and 490<p[3]<530]
    first=seq[0][0]
    out=dict(first_seen=first,left_censored=seq[0]==row["points"][0],
             nerve=hits[0]["t"] if hits else None,
             burst=next((x["t"] for x in hits if x["total"]>=1000),None),errors=r["errors"])
    pts=[x["enemies"].get(str(actor)) for x in r["frames"][:2]]
    if all(pts):
        start,end=np.array([p["pos"] for p in pts])
        out.update(pos=start.tolist(),velocity=(end-start).tolist(),
                   velocity_error=float(np.linalg.norm(end-start-row["velocity"])))
        t,_,x,y,*_=np.array([p for p in seq if 110.3<=p[0]<111.3]).T
        xy=cv.perspectiveTransform(np.float32([np.column_stack([x,y-19])])*.6,H)[0]
        out["offset"]=(start-np.mean(xy-(t-110.3)[:,None]*row["velocity"],axis=0)).tolist()
    return out

if __name__=="__main__":
    src=Path(sys.argv[1])
    marks=json.loads(src.read_text("utf8")) if src.exists() else observe(
        json.loads(Path(__file__).with_name("cage_v2.json").read_text("utf8")))
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    data={}
    for mode in sys.argv[3:]:
        data[mode]=rows={k:trial(conditional(f.plan_for(paths[k],k),k,"not_before"),mode,v)
                         for k,v in marks.items()}
        print(mode,len(rows),[(k,v["nerve"],v["burst"]) for k,v in rows.items()],
              np.median([v["velocity_error"] for v in rows.values() if "velocity_error" in v]),
              np.median([v["offset"] for v in rows.values() if "offset" in v],axis=0),flush=True)
    Path(sys.argv[2]).write_text(json.dumps(data,ensure_ascii=False,indent=1),"utf8")

