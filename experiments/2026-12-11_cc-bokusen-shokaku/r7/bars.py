"""Cross-check manual first skill colour changes on the six archived layouts."""
from align import cv,OUT,FILM,archive,json
from model import r6
import numpy as np

# Active SP strip left end per occupied board cell (normal 1600x900 camera).
STRIPS={(2,3):(465,476),(3,0):(602,246),(4,1):(696,298),(2,2):(478,383),(2,1):(488,298),(5,0):(796,246)}

def find(o,pos):
    x,y=STRIPS[pos]
    cap=cv.VideoCapture(str(FILM/o['part']/'battle.mp4'))
    start=o['frame']-10
    cap.set(1,start)
    frames=[]
    try:
        for f in range(start,start+31):
            ok,im=cap.read()
            if not ok: return
            live=im[79:106,445:1155,2].max()>190
            b,g,r=im[y:y+6,x+7:x+86].astype(float).transpose(2,0,1)
            orange=((r-g>40)&(r>170)&(b<65)).mean()>.65
            frames.append((f,live,orange))
    finally:cap.release()
    for i,(f,live,orange) in enumerate(frames):
        if i and live and not frames[i-1][1]:
            for j in range(i,len(frames)):
                if not frames[j][1]: break
                if frames[j][2]:return dict(resume=f,orange=frames[j][0],gap=j-i)
            return

def measure(n):
    p,l=archive(n)
    positions={}
    out={}
    for o in l['stream']:
        if 'event' not in o:continue
        a=p['events'][o['event']]
        if a['op']=='deploy': positions[a['name']]=tuple(a['pos'])
        if a['op']=='skill' and o.get('sp') and positions[a['name']] in STRIPS:
            out[o['id']]=find(o,positions[a['name']])
    return out

if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    names=[p.stem for p in sorted((OUT/'observed').glob('G3A??.json'))]
    with ProcessPoolExecutor(max_workers=3) as pool:
        out=dict(zip(names,pool.map(measure,names)))
    (OUT/'bars.json').write_text(json.dumps(out,indent=1)+'\n','utf8')
    for n,res in out.items(): print(n,{k:v['gap'] if v else None for k,v in res.items()})

