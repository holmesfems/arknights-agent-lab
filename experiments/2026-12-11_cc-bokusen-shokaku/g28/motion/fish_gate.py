"""Visual gate and first visible status icon. No clock edits."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import window,cv,np,Path,json,panel
from stamp_phase import onset

def observe(k):
    rows=[json.loads(s) for s in (panel.FILM/k/"index.jsonl").read_text("utf-8-sig").splitlines()]
    action=next(a["id"] for a,b in zip(rows,rows[1:]) if a["game_t"]<102.5 and b["game_t"]>103.05)
    def sample(m):
        dark=int((m[618:655,808:893].max(axis=2)<39).sum())
        return dark,m[500:587,828:1024].copy()
    return [x for x in window(k,action,sample) if 102.4<x[0]<104.7]

def fit(rows,ref):
    shadow=onset([n>1400 for t,i,d,(n,im) in rows])
    points=[]
    for t,i,d,(n,im) in rows:
        _,score,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(im,ref,cv.TM_CCOEFF_NORMED))
        points.append([t,i,x+828,y+500,round(score,4)])
    mark=onset([s>.8 and 848<=x<=868 for t,i,x,y,s in points])
    # Static gate at the original location can score 0.606 with the icon absent.
    good=[p for p in points if .1<p[0]-points[mark][0]<1.5 and p[4]>.62 and abs(p[3]-516)<3]
    if len(good)<18:raise ValueError("insufficient status movement")
    t,i,x,y,s=np.asarray(good).T
    speed,base=np.polyfit(t,x,1)
    if np.std(x-speed*t)>2:raise ValueError("unstable track")
    return dict(shadow=points[shadow][:2],mark=points[mark][:2],points=points,
                speed_px=round(float(speed),2),residual=round(float(np.std(x-speed*t)),2))

if __name__=="__main__":
    data=json.loads(Path(sys.argv[1]).read_text("utf8"))
    template=min(observe("D02"),key=lambda x:abs(x[0]-102.831))[-1][1][16:61,26:60]
    result={}
    for k,row in data.items():
        if not row.get("fit"):continue
        try:
            v=fit(observe(k),template)
            print(k,v["shadow"],v["mark"],v["speed_px"],v["residual"],flush=True)
            result[k]=v
        except (ValueError,StopIteration) as exc:print("skip",k,repr(exc))
    Path(sys.argv[2]).write_text(json.dumps(result,indent=1),"utf8")

