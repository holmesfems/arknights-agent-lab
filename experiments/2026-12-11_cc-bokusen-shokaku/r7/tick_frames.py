"""Offline JP replay observations. Video indices are not logical frames."""
from align import FILM, OUT, cv, r6, read_fill
import numpy as np

def measure(n,onset,cyan):
    v=cv.VideoCapture(str(FILM/n/'battle.mp4'))
    def take(start,count):
        v.set(1,start)
        for f in range(start,start+count):
            ok,im=v.read()
            if not ok:raise ValueError((n,f))
            yield f,im
    row=[]
    def clock(im):return round(float(read_fill(im[:,:,::-1],3)),3)
    try:
        for f,im in take(onset,5):
            row.append(cv.resize(im[430:488,900:988],(176,116)))
        # First clearly shorter arcs on both icons, by inspection of the strip.
        shrink={'G3A14':3,'G3A15':3,'G3A16':3,'G3A18':2,'G3A19':2,'G3A20':2,
                'G3A21':3,'G3A22':3,'G3A23':3}[n]
        gauges=[]
        for f,im in take(onset,shrink+1):gauges.append(clock(im))
        data=dict(onset=onset,shorter=onset+shrink,gauges=gauges,cyan=cyan[:4])
        for key,x,y,start,count in [('left',869,301,cyan[1][0]-150,134),
                                    ('middle',926,292,cyan[1][0]-19,12)]:
            prev=None
            for f,im in take(start,count):
                t=clock(im)
                if key=='left' and not 112.65<t<113.25:continue
                tile=im[y:y+55,x:x+52]
                score=int((tile.min(axis=2)>208).sum())
                if prev is not None and score>=42:
                    data[key]=[prev[:3],(f,t,score)]
                    row.extend([cv.resize(a,(110,116)) for a in (prev[3],tile)])
                    break
                prev=(f,t,score,tile.copy())
            if key not in data:raise ValueError((n,key))
        strip=np.hstack(row)
        label=np.zeros((23,strip.shape[1],3),np.uint8)
        cv.putText(label,f"{n}   v{onset}...{onset+4}   shorter +{shrink}                       left v{data['left'][1][0]}         middle v{data['middle'][1][0]}",
                   (5,17),0,.55,(255,255,255),1)
        return data,np.vstack([label,strip])
    finally:v.release()

if __name__=='__main__':
    out={};rows=[]
    cyan=r6.read(OUT/'fish_frames.json')
    for n,d in r6.read(OUT/'trago_frames.json').items():
        out[n],row=measure(n,d['onset']['frame'],cyan[n])
        print(n,out[n])
        rows.append(row)
    from trago_frames import extract
    from cages import detect
    for n in ('G3A21','G3A22','G3A23'):
        onset=extract(n)[0]['onset']['frame']
        v=cv.VideoCapture(str(FILM/n/'battle.mp4'))
        edges=[]
        try:
            v.set(1,onset+230)
            prev=None
            for f in range(onset+230,onset+390):
                ok,im=v.read()
                if not ok:raise ValueError(n)
                flag=detect(im)
                t=round(float(read_fill(im[:,:,::-1],3)),3)
                if prev and not prev[2] and flag and 114<t<117.2:
                    edges.extend([prev[:2],(f,t)])
                prev=(f,t,flag)
        finally:v.release()
        out[n],row=measure(n,onset,edges)
        print(n,out[n])
        rows.append(row)
    r6.save(OUT/'tick_frames.json',out,True)
    if not cv.imwrite(str(OUT/'tick_frames.jpg'),np.vstack(rows)):raise IOError()
