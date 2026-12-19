"""Look for the same half-width cyan bar as on the later left cage."""
from align import FILM, OUT, cv, json, read_fill, r6
import numpy as np

def measure(n,clock):
    idx={x['id']:round(x['wall_s']*30) for x in map(json.loads,(FILM/n/'index.jsonl').read_text('utf8').splitlines()) if 'wall_s' in x}
    v=cv.VideoCapture(str(FILM/n/'battle.mp4'))
    def score(im):
        b,g,r=im[405:411,598:640].astype(float).transpose(2,0,1)
        return round(float(((b-r>55)&(g-r>45)&(b>145)).mean()),3)
    try:
        f=idx['horse_start']
        v.set(1,f-35)
        marks=[51.4,51.7,52.1,52.5,52.8,53.1]
        samples={};all_scores=[]
        for j in range(f-35,f+90):
            ok,im=v.read()
            if not ok:raise IOError(n)
            t=round(float(read_fill(im[:,:,::-1],1)),3)
            if not 51.2<t<53.4:continue
            s=score(im)
            all_scores.append(s)
            for target in marks:
                if target not in samples or abs(t-target)<abs(samples[target][1]-target):
                    samples[target]=(j,t,s,im[272:438,552:741].copy())
        seq=list(samples.values())
        controls=[]
        for j in [clock['frames'][2]-2,clock['frames'][2]+2]:
            v.set(1,j)
            ok,im=v.read()
            if not ok:raise IOError(n)
            controls.append((j,round(float(read_fill(im[:,:,::-1],2)),3),score(im),im[272:438,552:741].copy()))
        for j,t,s,tile in seq+controls:
            cv.rectangle(tile,(45,132),(88,139),(0,255,255),1)
            cv.putText(tile,f'{n[2:]} v{j} {t:.2f}',(2,16),0,.47,(255,255,255),1)
        return dict(count=len(all_scores),peak=max(all_scores),samples=[x[:3] for x in seq+controls]),np.hstack([x[-1] for x in seq+controls])
    finally:v.release()

if __name__=='__main__':
    out={};strips=[]
    for n,obs in r6.read(OUT/'windup_frames.json').items():
        out[n],strip=measure(n,obs['mountain'])
        print(n,out[n]['count'],out[n]['peak'],out[n]['samples'][-2:])
        strips.append(strip)
    r6.save(OUT/'refresh_frames.json',out,True)
    if not cv.imwrite(str(OUT/'refresh_frames.jpg'),np.vstack(strips)):raise IOError()
