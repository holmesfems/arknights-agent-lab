"""Read both native and downscaled gauge estimates on stable normal-view frames."""
from align import cv,OUT,read_fill,r6
from pathlib import Path
import numpy as np
if __name__=='__main__':
    v=cv.VideoCapture(str(Path('F:/home/videos/2026-12-11 19-09-12.mp4')))
    assert v.get(3)==1920 and v.get(5)==60
    data=[]
    panels=[]
    for j in (13850,13856,13862,14024,14030,14036,14071,14075,14079):
        v.set(1,j)
        ok,f=v.read()
        assert ok
        a,b=[float(read_fill(im[:,:,::-1],4)) for im in (f,cv.resize(f,(1600,900)))]
        data.append(dict(frame=j,native=a,resized=b))
        if j in (13856,14030,14075):
            im=cv.resize(f,(480,270))
            cv.putText(im,f'f{j}   {a:.3f} / {b:.3f}',(6,255),0,.55,(0,255,255))
            panels.append(im)
    v.release()
    r6.save(OUT/'joint_film.json',data,True)
    assert cv.imwrite(str(OUT/'joint_film.jpg'),np.hstack(panels))
