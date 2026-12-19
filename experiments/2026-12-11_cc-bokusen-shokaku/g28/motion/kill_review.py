"""Read observed counter transitions from review_pair exports. Offline only."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys,json
import cv2 as cv
import numpy as np

# Manually verified D02 counter examples. Only these recordings have been checked.
ANCHORS={0:10,1:25,2:37,3:40,6:45,7:55,8:77,9:91,10:97,11:100,12:102,13:105,
         14:107,15:115,16:120,17:123,18:132,21:145,22:153}

def extract(folder,k,c):
    def digit(x):
        a=cv.imread(str(folder/"frames"/k/f"{x[1]}.jpg"))
        if a is None or a.shape[:2]!=(540,960):raise ValueError(x)
        return a[14:30,407:428].min(axis=2)
    with ThreadPoolExecutor(6) as pool:
        return np.clip(np.array(list(pool.map(digit,c)),dtype=float)-95,0,110)

def edges(c,labels):
    out=[]
    for j in range(3,len(c)-2):
        old,new=labels[j-1:j+1]
        if old<0 or new<=old or labels[j-3:j+3]!=[old]*3+[new]*3:continue
        if old!=(out[-1]["count"] if out else 0):raise ValueError("discontinuous counter")
        out.append(dict(count=new,prior=old,t=c[j][0],frame=c[j][1],gap=30*(c[j][0]-c[j-1][0])))
    return out

def compare(frames,observed):
    result=[]
    for e in observed:
        pred=next((x["t"] for x in frames if x["kills"]>=e["count"]),None)
        result.append(dict(e,pred=pred,error=None if pred is None else round(30*(pred-e["t"]),2)))
    return result

def attach(page,rows):
    controls='<nav><b>撃破数の変化</b><small>録画時刻へ移動　− は予測が早い　＋ は遅い　＊ は録画の間隔が広い</small><div id="counts" style="display:flex;gap:5px;flex-wrap:wrap"></div></nav>'
    code="""
for(const x of OBSERVED){
 const b=document.createElement('button');
 const sign=x.error>0?'+':'';
 b.textContent=x.count+'体 '+(x.error===null?'未到達':sign+x.error.toFixed(1)+'F')+(x.gap>2?'＊':'');
 b.style.color=x.error===null?'#9fb4cc':Math.abs(x.error)>5?'#ffb17f':'#72e8d4';
 b.title='録画 '+fmt(x.t)+'s  ／  予測 '+(x.pred===null?'未到達':fmt(x.pred)+'s');
 b.onclick=()=>{delta=0;seek(frame(x.t))};
 $('counts').append(b)
}
"""
    return page.replace("</nav>","</nav>"+controls,1).replace("if(D.preset)for",code.replace("OBSERVED",json.dumps(rows))+"if(D.preset)for").replace(
        "-earlier.html#","-earlier-kills.html#").replace("-current.html#","-current-kills.html#")

def build(folder):
    out={}
    for k in ("D02","A04"):
        for tag in ("current","earlier"):
            name=f"{k}-{tag}"
            page=(folder/(name+".html")).read_text("utf8")
            data=json.JSONDecoder().raw_decode(page.split("const D=",1)[1])[0]
            c=data["clock"]
            if tag=="current":
                a=extract(folder,k,c)
                if k=="D02":
                    refs=[np.median(a[np.abs(np.array(c)[:,0]-t)<.16],axis=0) for t in ANCHORS.values()]
                d=np.stack([np.abs(a-r).mean(axis=(1,2)) for r in refs],axis=1)
                labels=np.where(d.min(axis=1)<5,np.array(list(ANCHORS))[d.argmin(axis=1)],-1)
                observed=edges(c,labels.tolist())
                if not observed or observed[-1]["count"]<21:raise ValueError(k)
            rows=out[name]=compare(data["frames"],observed)
            # Limit navigation to the available simulation. A later kill remains in JSON.
            visible=[e for e in rows if e["t"]<=data["frames"][-1]["t"]]
            dest=folder/(name+"-kills.html")
            if dest.exists():raise FileExistsError(dest)
            dest.write_text(attach(page,visible),"utf8")
            errors=[abs(e["error"]) for e in rows if e["count"]<=21 and e["error"] is not None]
            print(name,len(errors),np.percentile(errors,[50,90]),np.mean(errors),sum(x<=5 for x in errors))
    (folder/"kill_review.json").write_text(json.dumps(out,indent=1),"utf8")
if __name__=="__main__":build(Path(sys.argv[1]))

