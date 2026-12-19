"""Measure the visible upper ring around the second S3 cast, at recording cadence."""
from align import FILM, OUT, cv, json, read_fill, r6
import numpy as np

def frames(n):
    idx=[json.loads(s) for s in (FILM/n/'index.jsonl').read_text('utf8').splitlines()]
    f=round(next(x['wall_s'] for x in idx if x.get('id')=='trago_again')*30)
    v=cv.VideoCapture(str(FILM/n/'battle.mp4'))
    try:
        v.set(1,f-8)
        seq={}
        for i in range(f-8,f+61):
            ok,im=v.read()
            if not ok:raise ValueError(n)
            b,g,r=im[185:254,715:790].astype(float).transpose(2,0,1)
            purple=int(((b>140)&(b-r>32)&(b-g>60)).sum())
            seq[i]=(im[241:278,634:686].copy(),round(float(read_fill(im[:,:,::-1],3)),3),purple)
        return seq
    finally:v.release()

# Manual readings of visible changes, relative to first purple effect.
# Missing entries moved behind other effects. These labels never enter combat.
LABELS={'G3A14':(6,9,39,55),'G3A15':(6,9,39,55),'G3A18':(6,8,39,55),
        'G3A20':(6,9,39,55),'G3A21':(6,9,39,56),'G3A22':(6,9,39,55),
        'G3A23':(6,9,39,55)}

if __name__=='__main__':
    out={};grid=[]
    cols=[-1,0,2,3,5,6,7,8,9,10,32,33,38,39,40,54,55,56]
    for n in r6.read(OUT/'tick_frames.json'):
        s=frames(n)
        start=next(i for i,x in s.items() if x[2]>500)
        labels=LABELS.get(n,())
        strip=np.hstack([cv.resize(s[start+j][0],(80,57)) for j in cols])
        header=np.zeros((39,strip.shape[1],3),np.uint8)
        cv.putText(header,f'{n} v{start}   '+('tracked' if labels else 'occluded'),(1,14),0,.47,(230,230,230),1)
        for k,j in enumerate(cols):
            color=(10,205,255) if j in labels else (210,210,210)
            cv.putText(header,f'{j:+}',(k*80+24,34),0,.5,color,1)
        grid.append(np.vstack([header,strip]))
        out[n]={key:[start+j,s[start+j][1]] for key,j in
                zip(('purple','large','small','repeat','flash'),(0,*labels))}
    r6.save(OUT/'preload_frames.json',out,True)
    if not cv.imwrite(str(OUT/'preload_frames.jpg'),np.vstack(grid)):raise IOError()
