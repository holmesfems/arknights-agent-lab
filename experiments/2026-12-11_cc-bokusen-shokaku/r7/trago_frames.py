"""Foot markers on the normal 1600x900 camera. Video offsets are not logic frames."""
from align import OUT,FILM,cv,read_fill,json,r6
import numpy as np

def extract(n):
    root=FILM/n
    idx={o['id']:round(o['wall_s']*30) for o in map(json.loads,(root/'index.jsonl').read_text('utf8').splitlines()) if 'wall_s' in o}
    v=cv.VideoCapture(str(root/'battle.mp4'))
    imgs=[];records=[];ring=[];counts=[]
    try:
        base=idx['trago_again']
        lower=idx['horse_again']
        marks=[base-43,base+6,base+41,base+55,lower+33,lower+57,idx['flock']-19,idx['wave2a']+7]
        v.set(1,marks[0])
        for f in range(marks[0],marks[-1]+1):
            if f not in marks and not lower+32<=f<=lower+47:
                v.grab()
                continue
            ok,pic=v.read()
            if not ok:raise ValueError((n,f))
            t=round(float(read_fill(pic[:,:,::-1],3)),3)
            rec=dict(frame=f,gauge=t)
            if lower+32<=f<=lower+47:
                b,g,r=pic[426:483,890:1055].astype(float).transpose(2,0,1)
                score=int(((g-r>26)&(b-r>19)&(g>50)&(g<160)&(g>b)).sum())
                counts.append(dict(**rec,pixels=score))
                crop=pic[377:510,852:1086].copy()
                cv.rectangle(crop,(0,0),(170,23),(12,12,12),-1)
                cv.putText(crop,f'{n[2:]} v{f} {t:.2f}',(2,18),0,.52,(255,255,255),1)
                ring.append(crop)
            if f not in marks:continue
            if f<lower:
                im=cv.resize(pic[220:310,608:708],(190,171),interpolation=cv.INTER_CUBIC)
            else:
                im=cv.resize(pic[334:520,839:1099],(239,171),interpolation=cv.INTER_AREA)
            records.append(rec)
            top=np.zeros((25,im.shape[1],3),np.uint8)
            cv.putText(top,f'{n[2:]} v{f} {t:.2f}',(5,18),0,.5,(245,245,245),1)
            imgs.append(np.vstack([top,im]))
    finally:v.release()
    i=next(i for i in range(2,len(counts)-3) if max(x['pixels'] for x in counts[i-2:i])<40
           and min(x['pixels'] for x in counts[i:i+3])>100)
    return dict(samples=records,onset=counts[i],scan=counts),np.hstack(imgs),np.hstack(ring[i-2:i+3])

if __name__=='__main__':
    result={};grid=[];rings=[]
    for path in sorted((OUT/'observed').glob('G3A??.json')):
        result[path.stem],img,panel=extract(path.stem)
        rings.append(panel)
        grid.append(img)
    if not cv.imwrite(str(OUT/'trago_rings.jpg'),np.vstack(rings)):raise IOError()
    r6.save(OUT/'trago_frames.json',result,True)
    if not cv.imwrite(str(OUT/'trago_frames.jpg'),np.vstack(grid)):raise IOError()

