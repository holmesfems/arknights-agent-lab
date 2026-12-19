"""Fit display timing and final walking distance separately on known films."""
from wang_interrupt import cv,np,OUT,FILM,json
from pathlib import Path
from statistics import mean,median
from wang_sweep import PAUSES

def measure(path,hit,k):
    cap=cv.VideoCapture(str(path))
    assert cap.get(5)==30*k
    cap.set(1,hit)
    frames=[]
    for i in range(85*k+1):
        ok,f=cap.read()
        assert ok
        frames.append(f[436:480,1505:1700].copy() if k==2 else f[365:403,1245:1407].copy())
    cap.release()
    tpl=frames[22][11:37,136:162] if k==2 else frames[13][7:29,122:144]
    def track(f):
        _,s,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(f,tpl,cv.TM_CCOEFF_NORMED))
        return x+(1518 if k==2 else 1256),s
    x,score=map(np.array,zip(*(track(f) for f in frames)))
    t=np.arange(len(x))/k
    x0=float(np.median(x[t<14]))
    end=float(np.median(x[t>=76]))
    assert min(score[76*k:])>.5 and np.ptp(x[t>=76])<=1
    sel=(t>=23)&(t<=60)
    m,c=np.polyfit(t[sel],x[sel],1)
    start=(x0-c)/m
    stop=(end-c)/m
    # Alternative way to estimate the in-game distance, assuming 0.35 tiles/s.
    tiles=.35*(stop-start)/30
    return dict(x0=x0,end=end,px_per_F=-m,start=start,stop=stop,tiles=tiles,
                errors={p:dict(start_F=abs(p-start),stop_F=abs(75-stop),
                               distance_px=(75-p)*(-m)-(x0-end),
                               moving_MAE_px=float(np.mean(abs(x[sel]-(x0+m*(t[sel]-p)))))) for p in PAUSES})

if __name__=='__main__':
    frames=json.loads((OUT/'wang_interrupt.json').read_text('utf8'))
    movies={'Run50':measure(Path('F:/home/videos/2026-12-11 19-09-12.mp4'),17153,2)}
    for n,a in frames.items():
        if 'exclude' not in a: movies[n]=measure(FILM/n/'battle.mp4',a['hit'],1)
    (OUT/'wang_walk_fit.json').write_text(json.dumps(movies,indent=1)+'\n','utf8')
    print(movies.pop('Run50'))
    for key in ('start','stop','tiles'):
        values=[x[key] for x in movies.values()]
        print(key,min(values),median(values),max(values))
    for p in PAUSES:
        print(p,*(round(mean(v['errors'][p][k] for v in movies.values()),3)
                  for k in ('start_F','distance_px','moving_MAE_px')))
