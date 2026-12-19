"""Extract visual measurements from the CE-6 recording; no simulator imports."""
import csv,sys
from pathlib import Path
import cv2 as cv
import numpy as np

def frames(v,start,end):
    v.set(cv.CAP_PROP_POS_FRAMES,2*start+480)
    for i in range(2*start,2*end):
        ok,m=v.read()
        if not ok:raise EOFError(i+480)
        yield i/2,m

def shadow(v):
    # Track the first dog's shadow by normalized luminance loss behind the red gate.
    v.set(cv.CAP_PROP_POS_FRAMES,720)
    ref=v.read()[1][515:523,1250:1630].astype(float)
    mask=(ref[:,:,2]<1.25*ref[:,:,0])&(ref[:,:,0]>26)
    centers=np.arange(1370,1546,.5)
    tpl=.49*np.clip((48-np.abs(np.arange(1250,1630)[None,:]-centers[:,None]))/12,0,1)
    for f,m in frames(v,153,187):
        val=m[515:523,1250:1630,0].astype(float)
        loss=np.where(mask,1-val/ref[:,:,0].clip(1),0).clip(-.05,.5)
        err=((tpl**2)*mask.sum(0)-2*tpl*loss.sum(0)).sum(1)
        yield (f,'shadow_x',centers[err.argmin()])

def bars(v):
    for start,end,regions in [
        (4390,4560,[('top',974,415),('second',977,547),('lower',1170,858)]),
        (4560,4850,[('lower',1170,858),('ling',988,854)]),
        (4860,5219,[('right',1283,412)])]:
        for f,m in frames(v,start,end):
            for name,x,y in regions:
                b,g,r=m[y,x:x+126].T.astype(int)
                yield (f,name+'_blue_px',int(((b>r+40)&(b>153)&(g>r+22)).sum()))
            if 4488<=f<4557 or 5100<=f<5126:
                for y,lo,hi in ([(421,1355,1423)] if f>5100 else [(417,995,1180),(547,995,1180)]):
                    b,g,r=m[y,lo:hi].T.astype(int)
                    ok=(r>g*1.48)&(r>b*1.8)&(r>48) if f>5100 else (r>g*1.5)&(r>b*1.8)&(r>100)&(g>35)
                    xs=np.flatnonzero(ok)
                    if len(xs)>=2:yield (f,'red_left_y'+str(y),int(lo+xs[0]))
if __name__=='__main__':
    v=cv.VideoCapture(sys.argv[1])
    if (v.get(3),v.get(4))!=(1920,1080) or abs(v.get(5)-60)>.01:raise ValueError('expected 1080p60')
    try:
        with Path(sys.argv[2]).open('w',encoding='utf-8-sig',newline='') as fp:
            writer=csv.writer(fp)
            writer.writerow(['video','gameF','measure','px'])
            for stream in (shadow(v),bars(v)):
                for f,name,x in stream:writer.writerow([int(480+2*f),f,name,x])
    finally:v.release()
