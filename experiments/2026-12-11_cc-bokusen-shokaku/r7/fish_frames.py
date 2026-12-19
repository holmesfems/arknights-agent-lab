"""Read the frame before and after each change, with the gauge clock."""
from align import FILM,OUT,cv,read_fill,r6
import numpy as np

def extract():
    panels=[]
    timings={}
    for name,obs in r6.read(OUT/'cyan.json').items():
        a,b,c=obs['segments'][:3]
        v=cv.VideoCapture(str(FILM/name/'battle.mp4'))
        row=[]
        timings[name]=[]
        try:
            for f in [a[0][0],b[0][0],c[1][0]+1]:
                v.set(1,f-1)
                for j in [f-1,f]:
                    ok,im=v.read()
                    if not ok:raise ValueError(name)
                    t=round(float(read_fill(im[:,:,::-1],3)),3)
                    timings[name].append((j,t))
                    tile=im[267:516,858:1118].copy()
                    cv.putText(tile,f'{name[2:]} f{j} {t:.3f}',(4,21),0,.55,(255,255,255),2)
                    cv.rectangle(tile,(54,228),(105,234),(0,255,255),1)
                    row.append(cv.resize(tile,(209,200),interpolation=cv.INTER_AREA))
        finally:v.release()
        panels.append(np.hstack(row))
    r6.save(OUT/'fish_frames.json',timings,True)
    if not cv.imwrite(str(OUT/'fish_frames.jpg'),np.vstack(panels)):raise IOError()
if __name__=='__main__':extract()

