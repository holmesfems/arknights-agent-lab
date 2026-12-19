"""Compare full-size short HP bar motion across the bend. No predicted timing in the detector."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import window,cv,np,Path,json,f,transition
from viewer import simulate,panel

def bar(im):
    b,g,r=im[360:475,580:760].astype(np.int16).transpose(2,0,1)
    mask=(r>148)&(r<245)&(r-g>62)&(g-b>10)&(g<160)&(g>55)&(b<103)
    opened=cv.morphologyEx(mask.astype(np.uint8),cv.MORPH_OPEN,np.ones((3,8),np.uint8))
    return [(x+580,y+360,w) for x,y,w,h in cv.connectedComponentsWithStats(opened)[2][1:,:4].tolist()
            if 3<=h<=8 and 9<=w<=15 and 50<=x<=115]

def detect(samples):
    def crossing(height):
        points=[(t,i,x,y) for t,i,_,bars in samples for x,y,w in bars if abs(y-height)<=2]
        if len(points)<3:raise ValueError((height,points))
        return points[len(points)//2]
    top=crossing(390)
    bottom=crossing(436)
    return dict(top=top,bottom=bottom,elapsed=round(top[0]-bottom[0],4))

def measure(k):
    rows=[json.loads(s) for s in (panel.FILM/k/"index.jsonl").read_text("utf-8-sig").splitlines()]
    j=next(i for i,x in enumerate(rows) if x["id"]=="pre_closure")
    a,b=rows[j-1:j+1]
    if [a["enemies"][0],b["enemies"][0]]!=[7,8]:raise ValueError(k)
    l=window(k,a["id"],bar)
    refs=np.stack([np.median([v[2].min(axis=2) for v in part],axis=0) for part in (l[:6],l[-6:])])
    labels=[7+int(np.abs(refs-x[2].min(axis=2)).mean(axis=(1,2)).argmin()) for x in l]
    if sorted(labels)!=labels:raise ValueError(("counter",k))
    return dict(**detect(l),counter=transition(l,labels,8))

def audit():
    names=list(json.loads(Path("g28/motion/ines_modes.json").read_text("utf8"))["labels"])
    groups={k:g for g,p in f.PANELS.items() for k in f.ev.observations(p)}
    data={}
    for k in ["A02","D01","B01"]+names+["G3A03","G3A04","G3A05","G3A06"]:
        row=data[k]=measure(k)
        row["group"]=groups.get(k,"repeat")
        p=f.build(int(k[-1])) if k.startswith("G3") else f.plan_for(f.PANELS[groups[k]],k)
        for m in ("wang-entry","mag-entry","mag-disk"):
            r=simulate(p,70,"direct-"+m)
            if r["errors"]:raise ValueError(r["errors"])
            log=r["log"]
            # The eighth counter change is observable independently of the enemy identity.
            kills=[e for e in log if e["event"]=="kill" and e["id"]<len(f.battle.DATA["spawns"])]
            if len(kills)<8:raise ValueError((k,m,"no eighth kill by 70s"))
            enemy=kills[7]["id"]
            row[m]=dict(pulses=[e["t"] for e in log if e["event"]=="pulse_target" and e["target"]==enemy and e["t"]<row["top"][0]],
                        bind=[e["t"] for e in log if e["event"]=="first_bind" and e["target"]==enemy],
                        enemy=enemy,kills=[kills[7]["t"]],error_f=round(30*(kills[7]["t"]-row["counter"]["first"][0]),4))
        print(k,row["elapsed"],row["counter"]["first"][0],*[row[m]["kills"] for m in ("wang-entry","mag-entry","mag-disk")],flush=True)
    return data

def summary(data):
    for g in ["all","validation","holdout","extra"]:
        for mode in ("wang-entry","mag-entry","mag-disk"):
            a=[abs(x[mode]["error_f"]) for k,x in data.items()
               if g in ("all",x["group"]) or g=="extra" and k in ("A02","B01","D01")]
            if a:print(g,mode,len(a),np.round([*np.percentile(a,[50,90]),np.mean(a)],2))

if __name__=="__main__":
    results=audit()
    summary(results)
    Path(sys.argv[1]).write_text(json.dumps(results,indent=1),"utf8")

