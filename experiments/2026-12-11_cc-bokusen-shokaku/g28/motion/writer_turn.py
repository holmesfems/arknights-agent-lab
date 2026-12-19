"""Post-turn writer HP bars before the right cage. Offline measurement only."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import window,cv,np,Path,json,f,conditional,configure
from stone_speed import H


def bars(im):
    b,g,r=im[403:515,819:1190].astype(np.int16).transpose(2,0,1)
    mask=(r>148)&(r<245)&(r-g>62)&(g-b>10)&(g<160)&(g>55)&(b<103)
    a=cv.morphologyEx(mask.astype(np.uint8),cv.MORPH_OPEN,np.ones((3,8),np.uint8))
    return [(x+819,y+403,w) for x,y,w,h in cv.connectedComponentsWithStats(a)[2][1:,:4].tolist()
            if 3<=h<=9 and 447<y+403<480 and w>=25]


def pair(points):
    front=[p for p in points if 34<=p[2]<=48 and 465<=p[1]<=475]
    back=[p for p in points if 64<=p[2]<=78 and 450<=p[1]<=462]
    if len(front)==len(back)==1 and front[0][0]<back[0][0]:
        return front[0],back[0]


def collect(k):
    rows=[]
    for t,i,_,pts in window(k,"drone",bars):
        marks=pair(pts)
        if marks and 109.8<=t<=112.5:
            rows.append([t,i,*marks])
    return rows


def positions(rows,dx=42,dy=41):
    xy=np.array([row[2:] for row in rows],dtype=np.float32)[:,:,:2]
    return cv.perspectiveTransform((xy+np.float32([dx,-dy]))*.6,H)


def compare(plan,mode,rows):
    if len(rows)<15:
        return dict(n=len(rows))
    b=configure(type("Trial",(f.Base,),{}),mode)(plan,False)
    r=b.run(113,sorted(set(x[0] for x in rows)),30)
    if r["errors"]:
        return dict(n=0,errors=r["errors"])
    frames={s["t"]:s for s in r["frames"]}
    paths=[sorted([e["pos"] for e in frames[t]["enemies"].values()
                   if e["name"]=="挟潮・来"]) for t,*_ in rows]
    if any(len(p)!=3 for p in paths):
        raise ValueError("expected three writers")
    # Only two bars are separable. Treat the left edge of the merged pair
    # as the middle enemy. Compare the gap without assigning an ID.
    sim=np.array(paths)[:,:2]
    obs=positions(rows)
    def mae(q):
        return float(np.abs(q-sim[:,:,0]).mean())
    tests=[mae(positions(rows,x,y)[:,:,0]) for x in (37,42,47) for y in (36,41,46)]
    return dict(n=len(rows),observed=np.median(obs[:,:,0],axis=0).tolist(),
                predicted=np.median(sim[:,:,0],axis=0).tolist(),x_mae=mae(obs[:,:,0]),
                sensitivity=[min(tests),max(tests)],
                gap_mae=float(np.abs(np.diff((obs-sim)[:,:,0],axis=1)).mean()))


if __name__=="__main__":
    path=Path(sys.argv[1])
    data=json.loads(path.read_text("utf8")) if path.exists() else {
        k:collect(k) for k in ("D02","A05","D03","A04","C01","F01","G01")}
    if not path.exists():
        path.write_text(json.dumps(data),"utf8")
    sources={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    report={}
    for mode in sys.argv[3:]:
        report[mode]={k:compare(conditional(f.plan_for(sources[k],k),k,"not_before"),mode,v)
                      for k,v in data.items()}
        good=[q for q in report[mode].values() if "x_mae" in q]
        print(mode,len(good),[q["n"] for q in good],
              [round(float(np.mean([q[a] for q in good])),4) for a in ("x_mae","gap_mae")] if good else None)
    Path(sys.argv[2]).write_text(json.dumps(report,indent=1),"utf8")
