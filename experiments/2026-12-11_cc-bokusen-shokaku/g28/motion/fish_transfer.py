"""Independent helmet motion and stone damage observations in existing 1x recordings."""
import sys
sys.path.insert(0,"g28/motion")
from fish_line import window,cv,np,Path,json,f,conditional,configure,H

def redness(im):
    b,g,r=im.astype(np.int16).transpose(2,0,1)
    return np.clip(r-np.maximum(g,b),0,200).astype("uint8")

def templates():
    a=window("D02","trago_again",lambda m:m[488:538,1078:1118].copy())
    b=window("D02","horse_again",lambda m:redness(m[291:323,894:970]))
    return min(a,key=lambda x:abs(x[0]-106.4))[3],next(x[3] for x in b if x[1]==5755)

def measure(k,refs):
    def motion(m):
        _,s,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(m[414:690,980:1190],refs[0],cv.TM_CCOEFF_NORMED))
        return [x+1000,y+439,round(s,3)]
    def hit(m):
        _,s,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(redness(m[255:350,855:1000]),refs[1],cv.TM_CCOEFF_NORMED))
        return [x+855,y+255,round(s,3)]
    track=[]
    for t,i,d,(x,y,s) in window(k,"trago_again",motion):
        if 105.35<=t<106.6 and s>.60 and abs(x-(1143-43*(t-105.37)))<25:
            track.append([t,i,x,y,s])
    scores=[(t,i,x,y,s) for t,i,d,(x,y,s) in window(k,"horse_again",hit) if 108.2<t<109.3]
    best=max(scores,key=lambda r:r[-1]) if scores else None
    result=dict(best=best,track=track)
    if len(track)>=12 and track[-1][0]-track[0][0]>.7:
        times,_,x,y,_=np.array(track).T
        # Helmet height inferred from horizontal travel in row 5. Offset sensitivity included.
        values=[]
        for offset in (70,80,90):
            world=cv.perspectiveTransform(np.float32([np.column_stack([x,y+offset])])*.6,H)[0]
            dx,dy=np.polyfit(times,world,1)[0]
            values.append([dx,dy,dx/dy])
        result.update(velocity=values)
    return result

def predict(p,mode):
    b=configure(type("Trial",(f.Base,),dict(trace_motion=True)),mode)(p,False)
    step=b.stones_fire
    path=[]
    leader=None
    def trace():
        nonlocal leader
        if 105.35<=b.t<106.6:
            candidates=[e for e in b.enemies.values() if e["name"]=="操戈" and
                        isinstance(e["route"],dict) and tuple(e["route"]["start"])==(9,5)]
            if candidates and leader is None:
                leader=min(candidates,key=lambda e:e["t"])["id"]
            if leader in b.enemies:
                path.append([b.t,*b.enemies[leader]["pos"]])
        step()
    b.stones_fire=trace
    r=b.run(111,[],30)
    if r["errors"]:raise ValueError(r["errors"])
    log=r["log"]
    fish=next(x for x in log if x["event"]=="spawn" and x["name"]=="浪裏玄跳"
              and x["pos"]==(5,5) and 100<x["t"]<107)
    hits=[x for x in log if x['event']=='hit' and x['target']==fish["id"] and x.get("damage_display") and 107<x["t"]<110]
    transfers=[x for x in log if x["event"]=="absorb" and x["target"]==fish["id"]]
    result=dict(spawn=fish["t"],hits=hits,transfers=transfers)
    if len(path)>5:
        t,x,y=np.array(path).T
        dx,dy=np.polyfit(t,np.column_stack([x,y]),1)[0]
        result.update(velocity=[dx,dy,dx/dy if abs(dy)>1e-6 else None])
    return result

if __name__=="__main__":
    src=json.loads(Path(sys.argv[1]).read_text("utf8"))
    out=Path(sys.argv[2])
    data=json.loads(out.read_text("utf8")) if out.exists() else {}
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    refs=templates()
    for k,v in src.items():
        if not v.get("fit"):continue
        if k not in data:data[k]=measure(k,refs)
        row=data[k]
        p=f.build(int(k[-1])) if k.startswith("G3") else conditional(f.plan_for(paths[k],k),k,"not_before")
        for mode in sys.argv[3:]:row[mode]=predict(p,mode)
        print(k,row["best"],len(row["track"]),np.round(row["velocity"][1],3) if "velocity"in row else None,
              [[round(x["amount"]) for x in row[m]["hits"]] for m in sys.argv[3:]],flush=True)
        out.write_text(json.dumps(data,indent=1,ensure_ascii=False,allow_nan=False),"utf8")

