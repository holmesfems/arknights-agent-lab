"""Align the uninterrupted 1x interval to both logged controls. No frame injection."""
from block_order import Probe,squad,DEST,r6
from pathlib import Path
import cv2 as cv
import numpy as np
import sys

def extract(path):
    v=cv.VideoCapture(str(path))
    assert v.isOpened() and v.get(5)==60 and v.get(3)==1920 and v.get(4)==1080
    v.set(1,10260)
    edges=[[],[]]
    panels=[]
    prev=None
    for i in range(10260,10646):
        ok,f=v.read()
        assert ok
        roi=[f[25:68,820:865],f[38:81,1765:1830]]
        panel=np.hstack([f[16:82,810:925],f[16:82,1600:1680],f[16:82,1760:1830],
                         cv.resize(f[130:385,930:1450],(180,66))])
        if prev is not None:
            for j in range(2):
                if cv.absdiff(prev[j],roi[j]).mean()>16:
                    edges[j].append(i)
                    for n,tile in [(i-1,last),(i,panel)]:
                        out=cv.copyMakeBorder(tile,0,0,85,0,cv.BORDER_CONSTANT)
                        cv.putText(out,str(n),(3,40),0,.7,(255,255,255))
                        panels.append(out)
        prev,last=roi,panel
    v.release()
    assert all(len(e)==2 for e in edges),edges
    assert cv.imwrite(str(DEST/'block_clock.png'),np.vstack(panels))
    return edges

def analyse(path):
    kills,(start,end)=extract(path)
    obs=r6.read(DEST.parents[1]/'g25_run50/observed.json')
    refs={row[1]:row[0] for row in obs['observations'] if isinstance(row,list) and len(row)>1}
    anchors=[(start,refs['s175_hoshiguma_s3']),(end,refs['s192_wait'])]
    times=[[round(t+(k-i)/60,6) for i,t in anchors] for k in kills]
    b=Probe(dict(squad.inputs(),seed=0))
    b.mode='deployment'
    b.run(330,pause=108.5)
    samples=[]
    for tick in range(3255,3266):
        b.run(330,pause=(tick+.5)/30)
        e=b.enemies[19]
        u=b.units[squad.HOS]
        samples.append(dict(frame=tick,x=e['pos'][0],free=u['p']['block']-sum(
            z['need'] for z in b.enemies.values() if z.get('block')==squad.HOS),
            inside=sum((a-c)**2 for a,c in zip(e['pos'],u['pos']))<=b.block_squared))
    predicted=[x['t'] for x in b.log if x['event']=='kill' and x['id'] in (14,15)]
    assert len(predicted)==2
    offsets=[[round((p-t)*30,2) for t in row] for p,row in zip(predicted,times)]
    # Conditional geometry only, assuming vacancies persist and no competing entrants.
    windows={}
    for delay in (0,1):
        first=max(times[-1])*30+delay
        windows[delay]=[[s['frame'] for s in samples if s['inside'] and s['frame']>=first
                         and s['frame']%3==phase] for phase in range(3)]
    result=dict(anchors=anchors,kills=kills,times=times,predicted=predicted,offsets=offsets,
                samples=samples,conditional_windows=windows)
    r6.save(DEST/'block_clock.json',result,True)
    print(anchors,times,offsets,windows)

if __name__=='__main__':
    analyse(Path(sys.argv[1] if len(sys.argv)>1 else 'F:/home/videos/2026-12-11 19-09-12.mp4'))
