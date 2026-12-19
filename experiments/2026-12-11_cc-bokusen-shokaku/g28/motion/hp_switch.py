"""Measure consecutive visible enemy HP bars in the G3 central lane, diagnostics only."""
import sys
from pathlib import Path
sys.path.insert(0,"g28/motion")
from viewer import panel,recording,simulate,f,json
import cv2 as cv
import numpy as np

def bars(im):
    if im.shape[:2] != (900,1600):
        raise ValueError("Expected original 1600x900 capture")
    b,g,r=cv.split(im[285:430,565:790].astype(np.int16))
    m=(r>163)&(r<245)&(r-g>68)&(g-b>20)&(g<155)&(g>65)&(b<103)
    a=cv.morphologyEx(m.astype(np.uint8),cv.MORPH_OPEN,np.ones((3,12),np.uint8))
    return sorted([(x+565,y+285,w,h) for x,y,w,h in cv.connectedComponentsWithStats(a)[2][1:,:4].tolist()
                   if 3<=h<=10 and 18<=w<=94],key=lambda q:q[1])

def scan(k):
    span={i:t for t,i,_ in recording(panel,k) if 67<t<88}
    v=cv.VideoCapture(str(panel.FILM/k/'battle.mp4'))
    out=[]
    try:
        v.set(1,min(span))
        for i in range(min(span),max(span)+1):
            if not v.grab():raise ValueError((k,i))
            if i in span:
                ok,im=v.retrieve()
                if not ok:raise ValueError((k,i))
                out.append((span[i],i,bars(im)))
    finally:v.release()
    return out

def transition(rows,count):
    # Require a short bar plus the newly appearing, nearly full bars.
    def present(row):
        widths=[r[2] for r in row[2]]
        return any(30<=w<=48 for w in widths) and sum(w>=76 for w in widths)>=count
    for j in range(len(rows)-2):
        a,b,c=rows[j:j+3]
        if c[1]-a[1]==2 and all(map(present,(a,b,c))):
            return a
    raise ValueError(("missing HP transition",count))

def trial(plan,mode):
    r=simulate(plan,87,mode)
    if r["errors"]:raise ValueError(r["errors"])
    logs=r["log"]
    # Pair the first two newly damaged actors in this lane by onset order.
    spawn={x["id"]:x["name"] for x in logs if x["event"]=="spawn"}
    seen=set()
    first=[]
    for x in logs:
        if x["event"]!="hit" or x["target"] not in spawn or x["amount"]<=0:continue
        i=x["target"]
        if i not in seen and x["t"]>67 and spawn[i] in ("抜山","真面目な「クヒツム」"):
            first.append(dict(**x,enemy=spawn[i]))
        seen.add(i)
    return dict(first=first,events=[x for x in logs if 69<x["t"]<86 and (
        x["event"]=="ranking" or x["event"] in ("attack","launch","impact") and
        x.get("name") in (f.battle.INES,f.battle.WANG,f.battle.CLOSURE))])

def samples(films):
    if films=="g3":
        for j in (3,4,5):
            film="G3A0"+str(j)
            yield film,scan(film),json.loads(Path("g28/ranged/calibrated/A0"+str(j)+".json").read_text("utf8"))
    elif films=="panels":
        from counter_wave import window,conditional
        groups={k:g for g,p in f.PANELS.items() for k in f.ev.observations(p)}
        names=json.loads(Path("g28/motion/ines_modes.json").read_text("utf8"))["labels"]
        for k in names:
            rows=[(t,i,r) for action in ("closure_again","mag_wait") for t,i,_,r in window(k,action,bars)]
            yield k,rows,conditional(f.plan_for(f.PANELS[groups[k]],k),k,"not_before")
    else:raise ValueError(films)

def main(out,films,modes):
    results={}
    for film,rows,p in samples(films):
        marks=[transition(rows,n) for n in (1,2)]
        d=results[film]=dict(marks=marks,samples=rows,modes={})
        print(film,[m[:2] for m in marks])
        for mode in modes:
            res=d["modes"][mode]=trial(p,mode)
            if [x["enemy"] for x in res["first"][:2]]!=["抜山","真面目な「クヒツム」"]:
                raise ValueError(res["first"])
            res["error"]=[round(30*(e["t"]-mark[0]),3) for mark,e in zip(marks,res["first"])]
            print(mode,[(x["t"],x["target"],x["source"]) for x in res["first"][:2]],res["error"])
    out.write_text(json.dumps(results,ensure_ascii=False),"utf8")

if __name__=="__main__":main(Path(sys.argv[1]),sys.argv[2],sys.argv[3:])
