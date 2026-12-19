"""Align independent HUD transitions to stamp gauge. Local recordings only."""
from utility import *
from align import read_fill,cv
import numpy as np
import csv
def movie(k):
    name='G3S'+str(k)
    p=FILM/name
    cap=cv.VideoCapture(str(p/'battle.mp4'))
    with (p/'battle.frames.csv').open() as f:
        clock=np.array([float(row['elapsed_sec']) for row in csv.DictReader(f)])
    anchors={x['id']:x['wall_s'] for x in read_rows(name)}
    assert cap.get(3)==1600 and cap.get(4)==900
    def at(t):return int(np.searchsorted(clock,t))
    def get(j):
        cap.set(1,j)
        return cap.read()[1]
    def digit(f):return f[27:53,694:722].astype(float)
    # Independently labelled from the stable counter between transitions.
    a=anchors['s035_deploy_suzuran']
    b=anchors['s039_saileach_s1_157']
    templates=[digit(get(at(t))) for t in (a+4,b+1,b+10)]
    out=[]
    tiles=[]
    for n,(start,end,cycle) in enumerate(((a+4,a+13,1),(b+1,b+15,2))):
        cap.set(1,at(start))
        for j in range(at(start),at(end)):
            ok,im=cap.read()
            assert ok
            before,after=[abs(digit(im)-tpl).mean() for tpl in templates[n:n+2]]
            if after<before and after<9:
                raw=float(read_fill(im[:,:,::-1],cycle))
                assert np.isfinite(raw)
                out.append(dict(kills=12+n,frame=j,t=raw,wall=clock[j]))
                break
        assert len(out)==n+1,(k,n,start,end,abs(templates[n]-templates[n+1]).mean())
        for i in (j-6,j):
            f=get(i)
            y=120 if n==0 else 270
            img=f[y:y+302,868:1170].copy()
            img[:38,:97]=f[20:58,672:769]
            img=cv.resize(img,(204,204))
            cv.putText(img,f'S{k} f{i}',(3,197),0,.5,(0,255,255))
            tiles.append(img)
    # Labels read manually from S27. Check for skipped counts per recording.
    ref=cv.VideoCapture(str(FILM/'G3S27'/'battle.mp4'))
    digits=[]
    for j in (2240,2300,2405,2410,2420):
        ref.set(1,j)
        digits.append(digit(ref.read()[1]))
    ref.release()
    a=next(x['wall_s'] for x in read_rows(name) if x['id'].startswith('s028_'))
    cap.set(1,at(a-10.6))
    early=[]
    for j in range(at(a-10.6),at(a-1)):
        ok,f=cap.read()
        assert ok
        ds=[abs(digit(f)-tpl).mean() for tpl in digits]
        count=int(np.argmin(ds))+2
        if min(ds)>=9 or count <= (early[-1]['kills'] if early else 2):continue
        t=float(read_fill(f[:,:,::-1],1))
        if np.isfinite(t):
            early.append(dict(kills=count,frame=j,t=t,wall=clock[j]))
    out=early+out
    if k==27:
        images=[]
        for j in (2250,2300,2395,2405,2410,2415):
            f=get(j)
            img=f[240:800,820:1460].copy()
            img[:60,:120]=f[:60,660:780]
            img=cv.resize(img,(384,336))
            cv.putText(img,f'f{j} {read_fill(f[:,:,::-1],1):.2f}s',(5,320),0,.6,(0,255,255))
            images.append(img)
        assert cv.imwrite(str(OUT/'utility_early.jpg'),np.vstack([np.hstack(images[:3]),np.hstack(images[3:])]))
        crops=[]
        for i,x,y in [(3354,900,145),(3366,900,145),(3402,900,145),(3462,900,145),(3750,1130,225),(3960,1070,430)]:
            im=get(i)[y:y+295,x:x+270].copy()
            cv.putText(im,f'f{i}',(4,285),0,.6,(0,255,255))
            crops.append(im)
        assert cv.imwrite(str(OUT/'utility_traces.jpg'),np.vstack([np.hstack(crops[:3]),np.hstack(crops[3:])]))
    cap.release()
    return out,np.hstack(tiles)
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool:results=list(pool.map(movie,S))
    data=dict(zip(S,[x[0] for x in results]))
    for k,x in data.items(): print(k,[(r['kills'],round(r['t'],2)) for r in x])
    r6.save(OUT/'utility_film.json',data,True)
    assert cv.imwrite(str(OUT/'utility_film.jpg'),np.vstack([x[1] for x in results]))
