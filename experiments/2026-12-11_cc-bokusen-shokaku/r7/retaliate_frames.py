"""Measure enemy ring step and ally HP flash independently in existing recordings."""
from align import FILM, OUT, cv, json, r6
import numpy as np

def window(n):
    idx=[json.loads(x) for x in (FILM/n/'index.jsonl').read_text('utf8').splitlines()]
    start=round(next(x['wall_s'] for x in idx if x.get('id')=='stone4')*30)
    v=cv.VideoCapture(str(FILM/n/'battle.mp4'))
    try:
        v.set(1,start+8)
        for i in range(start+8,start+30):
            ok,im=v.read()
            if not ok:raise ValueError(n)
            yield i,im[127:294,593:709].copy()
    finally:v.release()

def scan(n,refs):
    pics=dict(window(n));rows=[]
    for i,pic in pics.items():
        hp=np.median(pic[115:119,63:79,2])
        scores=[cv.minMaxLoc(cv.matchTemplate(pic[134:165,40:78,1],a,cv.TM_CCOEFF_NORMED))[1] for a in refs]
        rows.append((i,int(hp),round(scores[1]-scores[0],3)))
    t=next(i for i,h,d in rows if h>190)
    a=next(i for i,h,d in rows if d>0)
    print(n,t,a,[(i,h,d) for i,h,d in rows if abs(i-t)<3])
    return dict(hp=t,ring=a,scan=rows),np.hstack([pics[t+j] for j in range(-2,3)])

def fish(n,anchor,template):
    from cages import detect
    v=cv.VideoCapture(str(FILM/n/'battle.mp4'))
    try:
        v.set(1,anchor-7)
        rows=[];strip=[]
        for f in range(anchor-7,anchor+7):
            ok,im=v.read()
            if not ok:raise ValueError(n)
            roi=im[446:488,935:1000]
            count=round(cv.minMaxLoc(cv.matchTemplate(roi[:,:,1],template,cv.TM_CCOEFF_NORMED))[1],3)
            rows.append((f,bool(detect(im)),count))
            if anchor-2<=f<=anchor+5:
                strip.append(im[434:506,907:1007])
        t=next(f for f,h,k in rows if h)
        a=next(f for f,h,k in rows if k>=.8)
        print(n,t,a,rows)
        return dict(bar=t,ring=a,scan=rows),np.hstack(strip)
    finally:v.release()

if __name__=='__main__':
    ref=dict(window('G3A18'))
    refs=[ref[f][141:156,51:66,1] for f in (2241,2242)]
    v=cv.VideoCapture(str(FILM/'G3A18'/'battle.mp4'))
    v.set(1,6046)
    template=v.read()[1][466:481,959:974,1].copy()
    v.release()
    data={};strips=[];fishstrips=[]
    for n,obs in r6.read(OUT/'tick_frames.json').items():
        data[n],strip=scan(n,refs)
        cv.putText(strip,n,(2,18),0,.5,(255,255,255),1)
        strips.append(strip)
        data[n]['fish'],panel=fish(n,obs['cyan'][1][0],template)
        cv.putText(panel,n,(2,17),0,.5,(255,255,255),1)
        fishstrips.append(panel)
    if not cv.imwrite(str(OUT/'retaliate_fish.jpg'),np.vstack(fishstrips)):raise IOError()
    r6.save(OUT/'retaliate_frames.json',data,True)
    if not cv.imwrite(str(OUT/'retaliate_frames.jpg'),np.vstack(strips)):raise IOError()
