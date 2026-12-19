"""Measure the last contact and adjacent display samples in CE-6."""
import csv,sys
from pathlib import Path
import cv2 as cv,numpy as np
def edges(path,offset):
    v=cv.VideoCapture(str(path))
    if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError('1080p60 required')
    start=5500*2+offset
    v.set(1,start)
    try:
        for i in range(start,5542*2+offset):
            ok,m=v.read()
            if not ok:raise EOFError(i)
            b,g,r=m[548,762:940].T.astype(int)
            x=np.flatnonzero((r>b+55)&(r>140)&(g<155))
            x=x+762
            b,g,r=m[549,656:770].T.astype(int)
            ammo=np.count_nonzero((r>140)&(r>g*1.2)&(r>b*2))
            yield i,(i-offset)/2,int(x[0]) if len(x)>10 else None,int(ammo)
    finally:v.release()

def measure(path,offset):
    raw=list(edges(path,offset))
    # First sustained stationary left edge. A single duplicated frame does
    # not count as stopping. Enemy and operator HUD bars use separate strips.
    i=next(j for j in range(1,len(raw)-10) if raw[j][2] is not None and
           raw[j-1][2]!=raw[j][2] and all(x[2]==raw[j][2] for x in raw[j:j+10]))
    ammo,=[b for a,b in zip(raw,raw[1:]) if a[3]-b[3]>12]
    if raw[i-1][2] is None or raw[i-1][2]<raw[i][2]:raise ValueError('check HP edge')
    return raw[i],ammo,raw

def score(folder,paths):
    from holdout import prefix
    folder.mkdir(exist_ok=True,parents=True)
    opts=dict(block_poll=True,poll_window=True,contact_wait=True)
    rows=[]
    with (folder/'edge_pixels.csv').open('w',newline='',encoding='utf-8-sig') as fp:
        w=csv.writer(fp)
        w.writerow(['recording','index','F','left_px','ammo_px'])
        for skip,path,offset in zip((1,3),paths,(639,-1921),strict=True):
            stop,ammo,raw=measure(path,offset)
            w.writerows([(skip,*x) for x in raw])
            for mode,options in [('v8',{}),('window_wait',opts),('deferred',dict(opts,defer_block_target=True))]:
                result=prefix(skip,**options)[0].run_frames()
                log=result['log']
                block,=[e for e in log if e['event']=='block' and e['name']=='horn']
                # Identify by attack order: last S2 shell for skip=1, first
                # melee S2 for skip=3. No clock-based nearest match.
                attacks=[e for e in log if e.get('source')=='horn' and e['event']=='attack']
                first=next(e for e in attacks if e['targets']==[block['id']] and e['clip'].endswith('A_Loop')) if skip==3 else None
                if skip==1:
                    empty,=[e for e in log if e['event']=='empty']
                    first=next(e for e in attacks if e['launch']==empty['frame'])
                delay=first['launch']-block['frame']
                rows.append([skip,mode,stop[1],block['frame'],block['frame']-stop[1],
                    ammo[1],first['launch'],first['launch']-ammo[1],ammo[1]-stop[1],delay,
                    first['clip'],result['kills'],result['leaks'],result['frame']])
    with (folder/'contact.csv').open('w',newline='',encoding='utf-8-sig') as fp:
        csv.writer(fp).writerows([['omitted','model','stop_F','block_F','stop_error',
            'ammo_F','launch_F','launch_error','observed_interval','model_interval',
            'clip','kills','leaks','last_F'],*rows])
    for row in rows:print(*row)

def cadence(folder,paths):
    with (folder/'cadence.csv').open('w',newline='',encoding='utf-8-sig') as fp:
        writer=csv.writer(fp)
        writer.writerow(['video','start','samples','near_static','five_apart','intervals','estimated_changes_per_s'])
        for idx,(path,start) in enumerate(zip(paths,[9300,5400,9300,6930],strict=True),1):
            v=cv.VideoCapture(str(path))
            try:
                v.set(1,start)
                prev=None
                still=[]
                for i in range(start,start+300):
                    ok,m=v.read()
                    if not ok:raise EOFError(i)
                    a=m[260:870:3,580:1490:3,1].astype(np.int16)
                    if prev is not None and np.mean(abs(a-prev))<.8:still.append(i)
                    prev=a
                row=[idx,start,299,len(still),sum(np.diff(still)==5),len(still)-1,round(60*(299-len(still))/299,2)]
                writer.writerow(row)
                print(*row)
            finally:v.release()
if __name__=='__main__':
    if len(sys.argv)!=6:raise SystemExit('contact_edges.py OUT FIRST REPEAT TAKEOVER KEEP')
    out=Path(sys.argv[1])
    score(out,sys.argv[4:])
    cadence(out,sys.argv[2:])

