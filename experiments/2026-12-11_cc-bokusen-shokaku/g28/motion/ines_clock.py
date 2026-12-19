"""Film-only clock comparison. No timestamps are injected into Battle."""
from ines_transition import FILMS,EXTRA,window,f,conditional,simulate,gray,dump,sys,Path,np,cv
import gauge

def offset(rows):
    # Use just the first 13 frames, before the gauge reverses at 60 s.
    d=[30*(g-t) for t,_,_,(g,_) in rows[:13] if np.isfinite(g)]
    if len(d)<9 or np.ptp(d)>5:raise ValueError("unstable gauge")
    return float(np.median(d))

def fade(values):
    # Persistent loss of the blue component near the waist.
    j=next((i for i in reversed(range(len(values))) if values[i]>120),-1)+1
    if j<3 or j+2>len(values) or min(values[j-3:j])<135 or max(values[j:])>100:
        raise ValueError("ambiguous S2 end")
    return j

def measure(k):
    def crop(im):
        return gauge.read_fill(im[:,:,::-1],1),im[90:330,530:790].copy()
    start,mag,normal=[window(k,a,crop) for a in ("ines_again","mag","to59")]
    offsets=list(map(offset,[start,mag,normal]))
    blue=[float(im[76:102,109:150,0].mean()) for _,_,_,(_,im) in mag]
    j=fade(blue)
    t,i=mag[j][:2]
    row=dict(offsets=offsets,start=start[0][0],end=t,end_frame=i,blue=blue[j-3:j+2],
             duration_error=30*(t-start[0][0]-12))
    row["duration_relative"]=row["duration_error"]+offsets[1]-offsets[0]
    return row,mag[j-2:j+2],normal[:13]

def observe(folder):
    data={k:measure(k) for k in FILMS+EXTRA}
    refs=[gray(data[k][2][j][-1][1])[43:76,158:180] for k,j in (("D02",2),("D03",1),("A04",8))]
    out={}
    pics=[]
    for k,(row,edge,normal) in data.items():
        hits=[]
        for j,(t,i,_,(_,im)) in enumerate(normal):
            roi=gray(im)[39:81,151:187]
            p=max(float(cv.matchTemplate(roi,r,cv.TM_CCOEFF_NORMED).max()) for r in refs)
            if p>.80:hits.append((j,t,i,p))
        if len(hits)>1:raise ValueError((k,hits))
        if hits:
            j,t,i,p=hits[0]
            gap=30*(t-row["end"])
            row.update(shot=t,frame=i,score=p,gap=gap,relative=gap+row["offsets"][2]-row["offsets"][1])
        out[k]=row
        strip=np.hstack([m[15:123,103:195] for _,_,_,(_,m) in edge+normal])
        cv.putText(strip,k,(2,18),cv.FONT_HERSHEY_SIMPLEX,.53,(0,255,255),1)
        for col in [2]+([4+hits[0][0]] if hits else []):
            cv.rectangle(strip,(col*92,0),(col*92+91,107),(0,255,255),2)
        pics.append(strip)
    if not cv.imwrite(str(folder/"ines_clock.jpg"),np.vstack(pics)):raise ValueError(folder)
    return out

def audit(obs):
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    out={}
    for m in ("local-bounce","local-bounce-transition","nerve-bounce","nerve-bounce-transition"):
        results=out[m]={}
        for k,row in obs.items():
            if "shot" not in row:continue
            r=simulate(conditional(f.plan_for(paths[k],k),k,"not_before"),61,"direct-"+m)
            if r["errors"]:raise ValueError(r["errors"])
            log=[e for e in r["log"] if e.get("name")==f.battle.INES]
            end=next(e["t"] for e in log if e["event"]=="end" and e["t"]>55)
            shot=next(e["t"] for e in log if e["event"]=="launch" and e["t"]>=end)
            gap=30*(shot-end)
            results[k]=dict(end=end,shot=shot,gap=gap,absolute_error=30*(shot-row["shot"]),
                            gap_error=gap-row["gap"],relative_error=gap-row["relative"])
        print(m,[(name,np.round(np.percentile([abs(x[name]) for x in results.values()],[50,90]),2).tolist())
                 for name in ("absolute_error","gap_error","relative_error")])
    return out

if __name__=="__main__":
    folder=Path(sys.argv[1])
    obs=observe(folder)
    dump(folder/"ines_clock.json",dict(observed=obs,models=audit(obs)))

