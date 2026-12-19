"""Local JP recordings. All frame indices below are video indices."""
import csv
from align import FILM, OUT, cv, read_fill, json, r6
import numpy as np

def measure(n,obs):
    root=FILM/n
    idx={x['id']:round(x['wall_s']*30) for x in map(json.loads,(root/'index.jsonl').read_text('utf8').splitlines()) if 'wall_s' in x}
    with (root/'battle.frames.csv').open(encoding='utf-8-sig') as f:
        ts={int(r['frame']):float(r['elapsed_sec']) for r in csv.DictReader(f)}
    v=cv.VideoCapture(str(root/'battle.mp4'))
    def read(start,count):
        v.set(1,start)
        for i in range(start,start+count):
            ok,im=v.read()
            if not ok:raise IOError(n)
            yield i,im
    def span(a,b):return round((ts[b]-ts[a])*30,3)
    try:
        slow={};prev=None
        for i,im in read(idx['mag_s1']+50,166):
            patch=im[469:522,807:856].astype(float)
            change=round(float(abs(patch-prev).mean()),2) if prev is not None else 0
            prev=patch
            light=int((im[550:592,857:901].min(2)>215).sum())
            slow[i]=(change,light,round(float(read_fill(im[:,:,::-1],2)),3),im[448:633,787:968].copy())
        start=next(i for i,x in slow.items() if x[0]>=10)
        hit=next(i for i,x in slow.items() if x[1]>650)
        normal={i:(int(np.median(im[406:411,600:639,0])),round(float(read_fill(im[:,:,::-1],2)),3),
                   im[213:423,533:714].copy()) for i,im in read(idx['mag_wait']+10,50)}
        again=next(i for i,x in normal.items() if x[0]<100 and normal[i-1][0]>140)
        cap=obs['middle'][1][0]
        first,second=[obs['cyan'][i][0] for i in (1,3)]
        fish={i:im[312:510,883:1064].copy() for i,im in read(cap-1,first-cap+3)}
        def panel(pairs):
            pics=[]
            for f,tile in pairs:
                pic=cv.resize(tile,(144,145))
                cv.putText(pic,f'{n[2:]} v{f}',(2,14),0,.43,(255,255,255),1)
                pics.append(pic)
            return np.hstack(pics)
        m=panel([(i,slow[i][-1]) for i in (start-1,start,start+10,start+45,hit-1,hit)]+
                [(i,normal[i][-1]) for i in (again-18,again-12,again)])
        g=panel([(i,fish[i]) for i in (cap-1,cap,cap+2,cap+5,first-4,first-1,first,first+1)])
        data=dict(mountain=dict(frames=[start,hit,again],gauge=[slow[start][2],slow[hit][2],normal[again][1]],
                  slow_video=span(start,hit),estimate_f=round(span(start,hit)/5,2),
                  clock_check=[next(iter(slow.values()))[2],list(slow.values())[-1][2],span(min(slow),max(slow))],
                  motion=slow[start][0],flash=slow[hit][1]),
                  fish=dict(frames=[cap,first,second],capture_to_bar=span(cap,first),between_bars=span(first,second)))
        return data,m,g
    finally:v.release()

if __name__=='__main__':
    results={};ms=[];gs=[]
    for n,obs in r6.read(OUT/'tick_frames.json').items():
        results[n],m,g=measure(n,obs)
        ms.append(m);gs.append(g)
        print(n,results[n]['mountain'])
    r6.save(OUT/'windup_frames.json',results,True)
    for key,seq in [('mountain',ms),('fish',gs)]:
        if not cv.imwrite(str(OUT/f'windup_{key}.jpg'),np.vstack(seq)):raise IOError()
