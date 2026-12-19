"""Measure horizontal crossing offsets in ordinary unselected video segments."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import window,panel,cv,np,Path,json
from functools import lru_cache

@lru_cache(None)
def face():
    return cv.imread(str(panel.OUT/'G3A05/1124.jpg'),0)[237:281,473:506]

def crop(im):
    m=cv.resize(cv.cvtColor(im[325:525,650:1030],cv.COLOR_BGR2GRAY),(228,120),interpolation=cv.INTER_AREA)
    _,s,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(m,face(),cv.TM_CCOEFF_NORMED))
    return round(s,3),x+409,y+235

def crossing(rows):
    # Common screen line x=490. About 40 px/s. Exclude both bends.
    good=[(t,i,x,y,s) for t,i,x,y,s in rows if s>=.7 and 275<=y<=279 and 477<=x<=559]
    if len(good)<7:return None
    t,i,x,y,s=np.array(good).T
    if np.ptp(x)<6 or np.any(np.diff(t)<=0):return None
    v=float(np.polyfit(t,x,1)[0])
    if not -48<v<-32:return None
    times=t+(x-490)/40
    return dict(n=len(good),px_s=round(v,3),t=round(float(np.median(times)),4),
                mad=round(float(np.median(abs(times-np.median(times)))),4))

def measure(k):
    out={}
    for a,t in zip(['ines','stone','stone3','stone6','to59','mag_wait'],[5,14,23,36,53,75]):
        rows=[(round(h-t,4),i,x,y,s) for h,i,_,(s,x,y) in window(k,a,crop) if 5<h-t<8.6]
        out[t]=dict(points=rows,fit=crossing(rows))
    return out

if __name__=='__main__':
    d={}
    for k in sys.argv[2:]:
        d[k]=measure(k)
        print(k,[x['fit'] and x['fit']['t'] for x in d[k].values()],flush=True)
    for group,names in [("all",d),("holdout",["C01","F01","G01"])]:
        if not set(names)<=d.keys():continue
        fits=[[v["fit"] for v in d[k].values()] for k in names]
        if any(not v for row in fits for v in row):raise ValueError("missing crossing")
        x=np.array([[v["t"] for v in row] for row in fits])
        e=30*(x-np.median(x[:,:3],1)[:,None])
        print(group,np.median(x,0).round(3),np.median(e,0).round(2))
        from counter_wave import f
        schedule=f.battle.DATA["spawns"]
        first=f.battle.RULES["stamp_first"]
        period=f.battle.RULES["period"]
        times=list(next(iter(d.values())))
        for mode in ("base","queue","stamp","periodic"):
            n={"stamp":9,"periodic":6}.get(mode,0)
            shifts=np.array([sum(s["t"]<t for s in schedule) if mode=="queue" else
                n*max(0,np.ceil((t-first)/(period-n/30))) for t in times])
            print(mode,np.percentile(abs(e-(shifts-np.median(shifts[:3]))),[50,90]).round(2))
    Path(sys.argv[1]).write_text(json.dumps(d),'utf8')


