"""Offline marker observations, zero-based recorded frames (not game ticks)."""
from align import FILM,cv,r6,OUT
import numpy as np
from run50 import DEST

def sample(path,start,end,refs,keep,box,exclude):
    v=cv.VideoCapture(str(path))
    assert v.isOpened()
    v.set(1,start)
    data=[]
    tiles=[]
    for i in range(start,end+1):
        ok,f=v.read()
        assert ok
        if i==start:
            tpl=[f[y-r:y+r+1,x-r:x+r+1] for x,y,r in refs]
        if i in exclude: continue
        pts=[]
        for (x,y,r),t in zip(refs,tpl):
            _,score,_,(u,w)=cv.minMaxLoc(cv.matchTemplate(f[y-r-6:y+r+7,x-5*r:x+3*r],t,cv.TM_CCOEFF_NORMED))
            pts.append(dict(x=u+x-4*r if score>=.5 else None,score=round(score,3)))
        data.append(dict(frame=i,markers=pts))
        if i in keep:
            l,h,width,height=box
            g=cv.resize(f[h:h+height,l:l+width],(232,165))
            cv.putText(g,'f%d'%i,(3,160),0,.5,(0,255,255))
            tiles.append(g)
    v.release()
    return data,np.hstack(tiles)

if __name__=='__main__':
    a,x=sample(DEST.parents[3]/'tmp/cc/rec/run50.mp4',1516,1542,[(463,112,7)],
               [1516,1523,1527,1534,1539,1542],(377,38,142,101),range(1528,1533))
    b,y=sample(FILM/'G3S17/battle.mp4',11534,11740,[(928,221,10),(1023,221,10)],
               [11540,11610,11620,11670,11700,11740],(798,64,274,195),range(11623,11655))
    d,z=sample(FILM/'G3A18/battle.mp4',6316,6400,[],
               [6316,6328,6352,6382,6394,6400],(830,300,266,190),[])
    r6.save(DEST/'pause_film.json',dict(run50=a,G3S17=b),True)
    assert cv.imwrite(str(DEST/'pause_film.jpg'),np.vstack((x,y,z)))
    print([(p['frame'],[q['x'] for q in p['markers']]) for p in a+b if p['frame'] in
          (1516,1527,1534,1539,1542,11540,11610,11620,11670,11700,11740)])
