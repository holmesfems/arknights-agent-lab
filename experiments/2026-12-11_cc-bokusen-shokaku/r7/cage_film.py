"""Manual HUD edge labels on the JP Run50 original, zero-based 60 fps."""
from align import cv,OUT,read_fill,r6
import numpy as np
from pathlib import Path
import sys
EDGES=(12999,13060,13074,13083,13142,16307,16720,17206,17235)
SETS={
 'early':[12999,13060,13083,13102,13138,13142,13152,13225],
 'capture':[16168,16192,16208,16218,16235,16278,16307,16330],
 'late':[17198,17206,17229,17235,17250,17371,17405,17435,17470,17525,17575,17700]}
def main(path):
    cap=cv.VideoCapture(str(path))
    assert cap.get(5)==60 and cap.get(3)==1920
    cache={}
    def get(i):
        if i not in cache:
            cap.set(1,i)
            ok,f=cap.read()
            if not ok:raise ValueError(i)
            cache[i]=f
        return cache[i]
    def clock(i):
        cycle=3 if i<14000 else 4 if i<17000 else 5
        return float(read_fill(cv.resize(get(i),(1600,900))[:,:,::-1],cycle))
    data=[]
    strips=[]
    for n,j in enumerate(EDGES,24):
        # Do not use the reversed gauge during stamping. Estimate from 1x playback.
        anchor=12900 if j<14000 else 16650 if j==16720 else j
        t=clock(anchor)+(j-anchor)/60
        data.append(dict(kills=n,frame=j,anchor=anchor,estimated=round(t,3)))
        strip=np.hstack([get(i)[18:73,805:934] for i in (j-1,j)])
        strip=cv.copyMakeBorder(strip,24,0,0,0,cv.BORDER_CONSTANT)
        cv.putText(strip,f'f{j-1} / {j}   ~{t:.2f}s',(4,18),0,.48,(0,255,255))
        strips.append(strip)
    assert cv.imwrite(str(OUT/'cage_edges.jpg'),np.vstack([np.hstack(strips[i:i+3]) for i in range(0,9,3)]))
    for key,ids in SETS.items():
        tiles=[]
        for j in ids:
            crop=get(j)[100:580,925:1585] if key=='early' else get(j)[106:466,888:1428]
            img=cv.resize(crop,(380,268))
            img=cv.copyMakeBorder(img,36,0,0,0,cv.BORDER_CONSTANT)
            img[:36,:92]=cv.resize(get(j)[18:73,805:934],(92,36))
            cv.putText(img,f'f{j}',(102,25),0,.6,(0,255,255))
            tiles.append(img)
        assert cv.imwrite(str(OUT/f'cage_{key}.jpg'),np.vstack([np.hstack(tiles[i:i+4]) for i in range(0,len(ids),4)]))
    cap.release()
    r6.save(OUT/'cage_film.json',data,True)
    print(data)
if __name__=='__main__':
    main(Path(sys.argv[1] if len(sys.argv)>1 else 'F:/home/videos/2026-12-11 19-09-12.mp4'))
