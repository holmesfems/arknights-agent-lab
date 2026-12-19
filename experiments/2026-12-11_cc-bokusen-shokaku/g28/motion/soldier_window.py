"""Read two orange HP bars independently of combat. Native 1600x900 panel recordings."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import window,cv,np,Path,json,f,conditional
from stone_speed import H
from modes import configure

def bars(im):
    b,g,r=im[388:464,1200:1320].astype(np.int16).transpose(2,0,1)
    mask=(r>149)&(g>55)&(g<145)&(b<103)&(r-g>62)&(g-b>8)
    stats=cv.connectedComponentsWithStats(mask.astype('uint8'))[2]
    return sorted((int(y+388),int(x+1200),int(w)) for x,y,w,h,n in stats[1:]
                  if 25<=x<=45 and 6<=w<=68 and 3<=h<=10)

def disappear(rows,n):
    for j in range(3,len(rows)-2):
        block=rows[j-3:j+3]
        if block[-1][1]-block[0][1]!=5:continue
        if all(len(x[2])>=n for x in block[:3]) and all(len(x[2])<n for x in block[3:]):
            return rows[j][:2]

def damage_frame(k):
    def score(im):
        b,g,r=im[178:255,1200:1315].astype(np.int16).transpose(2,0,1)
        return int(((r>185)&(r-g>113)&(g-b>10)).sum())
    t,i,_,_=max((x for x in window(k,"stone4",score) if x[0]>34),key=lambda x:x[3])
    return t,i

def observe(k):
    early={}
    for action,sec in [('reset_center',24),('stone2',28)]:
        points=[]
        for t,i,_,a in window(k,action,bars):
            if abs(t-sec)>.2 or len(a)!=2:continue
            pts=np.float32([[[x+42,y-41] for y,x,w in a]])*.6
            points.append((t,cv.perspectiveTransform(pts,H)[0,:,1]))
        if len(points)>=5:
            early[str(sec)]=dict(n=len(points),t=float(np.median([p[0] for p in points])),
                                  y=np.median([p[1] for p in points],axis=0).tolist())
    rows=[(t,i,[v for v in a if v[0]>428 and v[2]<=14])
          for t,i,_,a in window(k,'stone3',bars) if 30.45<=t<=32.5]
    return dict(early=early,edges=[disappear(rows,n) for n in (2,1)],counts=[(i,len(a))for t,i,a in rows])

def trial(p,mode,v):
    b=configure(type("Trial",(f.Base,),{'trace_motion':True}),mode)(p,False)
    fire=b.stones_fire
    pts=[]
    def trace():
        if 23.7<b.t<28.3:
            ys=sorted(e["pos"][1] for e in b.enemies.values() if e["name"]=="操戈" and abs(e["pos"][0]-9)<.3)
            if len(ys)==2:pts.append((b.t,ys))
        fire()
    b.stones_fire=trace
    r=b.run(36,[],30)
    if r["errors"]:raise ValueError(r["errors"])
    log=r["log"]
    ids={x["id"] for x in log if x["event"]=="spawn" and x["name"]=="操戈" and tuple(x["pos"])==(9,2)}
    writers={x["id"] for x in log if x["event"]=="spawn" and x["name"]=="挟潮・来"}
    transfers=[x for x in log if x["event"]=="absorb" and x["id"] in ids and x["target"] in writers]
    damage=[x["amount"] for x in log if x["event"]=="hit" and x["target"] in writers and x.get("damage_display")]
    yerr={}
    for sec,point in v["early"].items():
        if not pts:continue
        t,y=min(pts,key=lambda a:abs(point["t"]-a[0]))
        if abs(t-point["t"])<.05:yerr[sec]=float(np.abs(np.array(y)-point["y"]).mean())
    errors=[round(30*(e["t"]-a[0]),3) if a else None for e,a in zip(transfers,v["edges"])]
    return dict(transfers=transfers,damage=damage,yerr=yerr,errors=errors)

if __name__=="__main__":
    path=Path(sys.argv[1])
    obs=json.loads(path.read_text("utf8")) if path.exists() else {}
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    for k in ('D02','D03','A05','G01','F01','A04','C01'):
        if k not in obs:obs[k]=observe(k)
        if "damage_frame" not in obs[k]:obs[k]["damage_frame"]=damage_frame(k)
        print(k,obs[k]["edges"],flush=True)
        path.write_text(json.dumps(obs,indent=1),"utf8")
    res={}
    for mode in sys.argv[3:]:
        rows=res[mode]={k:trial(conditional(f.plan_for(paths[k],k),k,"not_before"),mode,v) for k,v in obs.items()}
        a=[abs(t) for v in rows.values() for t in v["errors"] if t is not None]
        y=[x for v in rows.values() for x in v["yerr"].values()]
        print(mode,len(y),np.mean(y),len(a),np.percentile(a,[50,90]) if a else None,[v["damage"] for v in rows.values()])
    Path(sys.argv[2]).write_text(json.dumps(res,indent=1),"utf8")

