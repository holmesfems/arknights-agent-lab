"""Measure the left turn from orange HP bars. Coordinates are screen pixels."""
from live_fall import *
def bars(x):
    part=x[355:489,865:1125]
    mask=cv2.inRange(part,(30,85,179),(80,135,245))
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((2,5),np.uint8))
    stats=cv2.connectedComponentsWithStats(mask)[2][1:]
    return sorted([(int(a+865),int(b+355),int(w)) for a,b,w,h,n in stats
                   if 40<=w<=64 and 3<=h<=9 and n>=.6*w*h],key=lambda r:-r[1])
def track(k):
    folder=FILM/f'G3A{k}'
    d={r['id']:r for r in rows(k)}
    v=cv2.VideoCapture(str(folder/'battle.mp4'))
    with (folder/'battle.frames.csv').open(encoding='utf-8-sig') as f:
        ts=np.array([float(r['elapsed_sec']) for r in csv.DictReader(f)])
    r=d['to_cut2']
    # Anchor to the next gauge sync. Ignore deployment animation and final pause.
    last=r['wall_s']-.22
    lo=np.searchsorted(ts,d['trago_again']['wall_s']+.42)
    v.set(1,int(lo))
    result=[]
    for i in range(lo,np.searchsorted(ts,last)):
        ok,x=v.read()
        if not ok:break
        found=bars(x)
        t=round(float(r['game_t']+ts[i]-last),3)
        if result:found=[z for z in found if abs(z[0]-result[-1][2])<=5+32*(t-result[-1][0])]
        if found:result.append([t,i,*found[0]])
    v.release()
    t,_,x,y,w=np.asarray(result).T
    candidates=[]
    for bend in np.arange(104,107,.0333333):
        X=np.column_stack([np.ones_like(t),np.minimum(t-bend,0),np.maximum(t-bend,0)])
        par=np.linalg.lstsq(X,x,rcond=None)[0]
        residual=np.abs(X@par-x)
        candidates.append((np.mean(residual),bend,*par))
    best=[round(float(a),3) for a in min(candidates)]
    # A breakpoint cannot be estimated if footage starts after the turn.
    if min(t)>best[1]-.2 or max(t)<best[1]+.2:best=None
    return dict(run=k,bar=result,fit=best)
if __name__=='__main__':
    for k in map(int,sys.argv[1:]):
        a=track(k)
        print(k,a['fit'],a['bar'][::35])
        (HERE/f'live_track_{k}.json').write_text(json.dumps(a),'utf8')
