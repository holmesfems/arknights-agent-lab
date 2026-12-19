"""The original 60 fps Run 50, not the 4 fps proxy."""
from wang_interrupt import OUT,cv,np,json
from pathlib import Path
import sys

def extract(path):
    cap=cv.VideoCapture(str(path))
    assert cap.isOpened() and cap.get(5)==60 and cap.get(3)==1920 and cap.get(4)==1080
    cap.set(1,17140)
    frames={}
    for i in range(17140,17311):
        ok,im=cap.read()
        assert ok
        frames[i]=im[210:490,1470:1730].copy()
    cap.release()
    def orange(f):
        b,g,r=cv.split(f[9:78,138:222])
        return int(((r>150)&(g<110)&(b<75)).sum())
    hit=next(i for i,f in frames.items() if orange(f)>300)
    tpl=frames[17175][237:263,171:197]
    track=[]
    for i in range(hit,hit+141):
        im=frames[i]
        _,s,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(im[226:270,35:230],tpl,cv.TM_CCOEFF_NORMED))
        track.append(dict(frame=i,F=(i-hit)/2,x=x+1518,y=y+449,corr=round(s,3),orange=orange(im)))
    xs=np.array([q['x'] for q in track])
    t=np.arange(len(xs))/2
    x0=float(np.median(xs[t<14]))
    def onset(delta):
        return next(i for i in range(len(xs)-3) if max(xs[i:i+4])<=x0-delta)
    def fit(a,b):
        k=(t>=a)&(t<=b)
        m,c=np.polyfit(t[k],xs[k],1)
        return dict(window=[a,b],speed_px_F=round(float(m),4),fit_F=round(float((x0-c)/m),3))
    a,b=onset(1),onset(2)
    result=dict(hit=hit,x0=x0,one_px=hit+a,two_px=hit+b,first_F=[a/2,b/2],
                fits=[fit(23,60),fit(21,45),fit(30,55)],track=track)
    panels=[]
    for j in [-1,0,8,30,a-1,a,b,44]:
        g=frames[hit+j].copy()
        label='f%d  %+.1fF'%(hit+j,j/2)
        if j>=0: label+='  x%d'%xs[j]
        g=cv.copyMakeBorder(g,26,0,0,0,cv.BORDER_CONSTANT,value=(30,25,22))
        cv.putText(g,label,(4,19),0,.49,(0,255,255))
        panels.append(g)
    assert cv.imwrite(str(OUT/'wang_run50_60.png'),np.vstack([np.hstack(panels[:4]),np.hstack(panels[4:])]))
    (OUT/'wang_run50_60.json').write_text(json.dumps(result,indent=1)+'\n','utf8')
    print({k:v for k,v in result.items() if k!='track'})
    print('minimum correlation',min(q['corr'] for q in track))

if __name__=='__main__':
    extract(Path(sys.argv[1] if len(sys.argv)>1 else 'F:/home/videos/2026-12-11 19-09-12.mp4'))
