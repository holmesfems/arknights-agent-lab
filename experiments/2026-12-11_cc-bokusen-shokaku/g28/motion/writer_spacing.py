"""Measure writer spacing separately from glyph animation and hit timing."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import window,cv,np,Path,json,f,conditional
from stone_speed import H
from modes import configure

def bars(im):
    b,g,r=im[140:600,918:1190].astype(np.int16).transpose(2,0,1)
    mask=(r>149)&(g>55)&(g<145)&(b<103)&(r-g>62)&(g-b>8)
    out=[]
    for x,y,w,h,n in cv.connectedComponentsWithStats(mask.astype('uint8'))[2][1:]:
        if not (40<=w<=65 and 3<=h<=9):continue
        px=cv.perspectiveTransform(np.float32([[[x+918+42,y+140-41]]])*.6,H)[0,0]
        if abs(px[0]-7)<.3:out.append([float(px[1]),int(w)])
    return sorted(out)

WINDOWS={'mag_wait':84,'mountain':91,'mantra_s3':97,'to107':103}

def early(im):
    # Only count separate long HP bars during the approach from the right.
    b,g,r=im[396:450,1200:1440].astype(np.int16).transpose(2,0,1)
    mask=(r>149)&(g>55)&(g<145)&(b<103)&(r-g>62)&(g-b>8)
    return sum(1 for x,y,w,h,n in cv.connectedComponentsWithStats(mask.astype('uint8'))[2][1:]
               if 60<=w<=94 and 3<=h<=9)

def early_sample(k):
    rows=[a for t,i,d,a in window(k,"trago_s3",early) if 35.1<=t<=36.5]
    return dict(n=len(rows),one=rows.count(1),two=rows.count(2))

def sample(k):
    result={}
    for action,sec in WINDOWS.items():
        rows=[(t,i,a) for t,i,_,a in window(k,action,bars)
              if abs(t-sec)<.2 and len(a)==3]
        if len(rows)<5:continue
        result[str(sec)]=dict(count=len(rows),frame=rows[len(rows)//2][1],
            t=float(np.median([r[0] for r in rows])),
            y=np.median([np.array(r[2])[:,0] for r in rows],axis=0).tolist())
    return result

def trial(p,mode,obs):
    b=configure(type("Trial",(f.Base,),{}),mode)(p,False)
    step=b.stones_fire
    samples=[]
    def trace():
        if any(abs(t-b.t)<.08 for t in WINDOWS.values()):
            ys=sorted(e["pos"][1] for e in b.enemies.values() if e["name"]=="挟潮・来")
            if len(ys)==3:samples.append((b.t,ys))
        step()
    b.stones_fire=trace
    r=b.run(104,[],30)
    if r["errors"]:raise ValueError(r["errors"])
    result={}
    for s,row in obs.items():
        t,y=min(samples,key=lambda z:abs(z[0]-row['t']))
        if abs(t-row['t'])>.10:continue
        err=np.array(y)-row["y"]
        result[s]=dict(t=t,y=y,mae=float(np.abs(err).mean()),
                       gap=float(np.abs(np.diff(err)).mean()))
    return dict(samples=result,writes=[x for x in r["stage_events"] if "write" in x["op"] and "id" in x])

if __name__=="__main__":
    path=Path(sys.argv[1])
    data=json.loads(path.read_text("utf8")) if path.exists() else {}
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    for k in ('D02','D03','A05','G01','F01','A04','C01'):
        if k not in data:data[k]=sample(k)
        path.write_text(json.dumps(data,indent=1),"utf8")
    res={"visible_bars":{k:early_sample(k) for k in data}}
    print(res)
    for mode in sys.argv[3:]:
        rows=res[mode]={k:trial(conditional(f.plan_for(paths[k],k),k,"not_before"),mode,v)
                         for k,v in data.items()}
        for s in map(str,WINDOWS.values()):
            a=[v["samples"][s] for v in rows.values() if s in v["samples"]]
            print(mode,s,len(a),*[round(np.mean([x[m] for x in a]),4) for m in ("mae","gap")])
    Path(sys.argv[2]).write_text(json.dumps(res,indent=1),"utf8")

