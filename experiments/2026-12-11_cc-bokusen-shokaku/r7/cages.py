"""Observe a stationary cyan bar above the bottom edge of tile (6,3)."""
from align import cv,OUT,FILM,archive,read_fill,json
import numpy as np
from itertools import groupby

def detect(im):
    b,g,r=im[497:501,913:962].astype(float).transpose(2,0,1)
    return ((b>145)&(g>122)&(b-r>62)&(g-r>45)).mean()>.9

def clip(name):
    _,log=archive(name)
    rows=[o for o in log['stream'] if 109<=o['t']<=123 and o['part']==name]
    v=cv.VideoCapture(str(FILM/name/'battle.mp4'))
    hits=[]; tiles={}
    points=[114.45,117.27,119.25]
    try:
        start=rows[0]['frame']
        v.set(1,start)
        for f in range(start,rows[-1]['frame']):
            ok,im=v.read()
            if not ok: raise ValueError('Incomplete recording')
            if im[79:106,445:1155,2].max()<190: continue
            t=float(read_fill(im[:,:,::-1],3))
            if not 109<t<123: continue
            present=bool(detect(im))
            if present: hits.append((f,round(t,3)))
            for pt in points:
                d=abs(t-pt)
                if d<.11 and (pt not in tiles or d<tiles[pt][0]):
                    tile=im[299:520,700:1120].copy()
                    cv.rectangle(tile,(211,195),(264,204),(0,255,255),1)
                    cv.putText(tile,f'{name} f{f} {t:.2f}s',(3,20),0,.56,(255,255,255),2,cv.LINE_AA)
                    tiles[pt]=(d,tile,dict(f=f,t=round(t,3),cyan=present))
    finally: v.release()
    segments=[]
    for _,g in groupby(enumerate(hits),key=lambda p:p[1][0]-p[0]):
        seq=[p[1] for p in g]
        if len(seq)>=3: segments.append([seq[0],seq[-1]])
    return dict(segments=segments,samples=[tiles[t][2] for t in points]),np.hstack([tiles[t][1] for t in points])

if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    names=[p.stem for p in sorted((OUT/'observed').glob('G3A??.json'))]
    with ProcessPoolExecutor(max_workers=3) as pool:
        items=list(pool.map(clip,names))
    results={n:k[0] for n,k in zip(names,items)}
    (OUT/'cyan.json').write_text(json.dumps(results,indent=1)+'\n','utf8')
    assert cv.imwrite(str(OUT/'cyan.jpg'),np.vstack([i[1] for i in items]))
    for n,r in results.items(): print(n,r['segments'],[o['cyan'] for o in r['samples']])

