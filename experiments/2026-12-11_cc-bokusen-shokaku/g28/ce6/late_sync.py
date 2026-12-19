"""Cross-recording motion alignment and HP readout after the CE-6 takeovers."""
from pathlib import Path
from statistics import median
import csv,sys
import numpy as np
import cv2 as cv
from takeover import extract,table,health_columns
from keep_audit import scan,MARKS
from scan_audit import UNIT
from volley_audit import PROJECTED,run_chart

def frames(path,first,count):
    v=cv.VideoCapture(str(path))
    try:
        if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError(path)
        v.set(1,first)
        for j in range(count):
            ok,m=v.read()
            if not ok:raise EOFError(first+j)
            yield m
    finally:v.release()

def motion(path,start,count,roi):
    l,t,r,b=roi
    return np.array([cv.resize(cv.cvtColor(m[t:b,l:r],cv.COLOR_BGR2GRAY),
                    ((r-l)//4,(b-t)//4),interpolation=cv.INTER_AREA)
                    for m in frames(path,start,count)],dtype=np.float32)

def compare(x,y):
    # y has five extra samples at either end. Account for a small camera shift.
    x=x[4:]-x[:-4]
    y=y[4:]-y[:-4]
    n,h,w=x.shape
    costs=[min(float(np.mean(np.abs(x[:,2:-2,2:-2]-y[i:i+n,2+j:h-2+j,2+k:w-2+k])))
               for j in (-1,0,1) for k in (-1,0,1)) for i in range(11)]
    if np.argmin(costs) in (0,10):raise ValueError('alignment minimum at boundary')
    return int(np.argmin(costs))-5,costs

def align(paths):
    # Clips 1, 3, 4. Origins from the previous DP audit.
    offsets=[480,639,-1921]
    right=(1410,176,1650,852)
    left=(550,210,946,590)
    for label,a,b,area,starts,length in [
        ('1-4',0,2,right,range(4930,5150,30),60),
        ('1-3',0,1,right,[5180,5192],24),
        ('3-4',1,2,left,[5225,5255,5295,5330,5370,5410,5440,5475],60)]:
        base=2*min(starts)
        count=2*max(starts)-base+length
        x=motion(paths[a],offsets[a]+base,count,area)
        y=motion(paths[b],offsets[b]+base-5,count+10,area)
        for f in starts:
            i=2*f-base
            shift,cost=compare(x[i:i+length],y[i:i+length+10])
            yield [label,f,length,shift,*cost]

def drops(seq):
    prev=seq[0]
    for i,x in enumerate(seq):
        if abs(x-prev)>1:
            yield 11730+i
            prev=x

def bar(path):
    strips=np.array([m[540:544,656:782].copy() for m in frames(path,11730,590)])
    yield ['blue',*drops((strips[:,0,:,0]>153).sum(axis=1).astype(int))]
    for threshold in (35,40,50,60,70,80):
        counts=[int(health_columns(m,threshold).sum()) for m in strips]
        yield [threshold,*drops(counts)]

def save(out,name,head,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as fp:
        csv.writer(fp).writerows([head,*rows])

def summon_edges(path):
    # Remeasure the light onsets and the later HP losses in one pass.
    widths=[]
    indices={round(2*t-1921) for group in MARKS[3] for t in group}
    onsets=set()
    previous=False
    for i,m in enumerate(frames(path,7920,9100-7920),7920):
        gray=cv.cvtColor(m[254:396,1360:1560],cv.COLOR_BGR2GRAY)
        flash=np.count_nonzero(gray>=241)>=400
        if flash and not previous:onsets.add(i)
        previous=flash
        if 5258*2-1921<=i<5508*2-1921:
            b,g,r=m[411:414,1280:1415].astype(np.int16).transpose(2,0,1)
            widths.append(int(np.median(((b>r+40)&(b>153)&(g>r+22)).sum(axis=1))))
    if not indices<=onsets:raise ValueError(('missing flashes',indices-onsets))
    losses=[5258*2-1921+i for i in range(2,len(widths)-2) if widths[i-1]-widths[i]>10
            and min(widths[i-2:i])-max(widths[i:i+3])>10]
    return sorted(indices),losses

def audit(out,paths,settings=PROJECTED):
    out.mkdir(exist_ok=True,parents=True)
    matches=list(align(paths))
    save(out,'alignment.csv',['pair','start_F','images','shift',*range(-5,6)],matches)
    shifts={p:median(r[3] for r in matches if r[0]==p) for p in ('1-3','1-4','3-4')}
    if shifts['1-4']-shifts['1-3']!=shifts['3-4']:raise ValueError(shifts)
    print(shifts)
    sensitivity=list(bar(paths[1]))
    save(out,'bar.csv',['contrast','first','second','third'],sensitivity)
    obs=extract(paths[1])
    if obs['horn']!=dict((r[0],r[1:]) for r in sensitivity)[50]:raise ValueError('inconsistent bar extraction')
    origins=[i-2*f for i,f in zip(obs.pop('dp'),range(5220,5761,90),strict=True)]
    if median(origins)!=639:raise ValueError(origins)
    rows=[]
    def add(clip,k,j,i,p):
        o=639 if clip==3 else -1921
        dp=(i-o)/2
        relative=dp-shifts[f'1-{clip}']/2
        rows.append([clip,k,j,i,p,dp,p-dp,relative,p-relative])
    third=run_chart(settings,22,1)
    predicted=table(dict(events=[e for e in third['log'] if e['frame']>=5000]))
    for k,indices in obs.items():
        for j,(i,p) in enumerate(zip(indices,predicted[k],strict=True),1):add(3,k,j,i,p)
    fourth=run_chart(settings,22,3)
    log=fourth['log']
    edges=scan(paths[2],7920,10140)
    if edges['dp']!=list(range(7979,10140,180)) or edges['life']!=edges['hud'][-1:]:
        raise ValueError(edges)
    visible={e['frame']:e['count'] for e in log if e['event']=='kill' and e['frame']>=4921}
    if list(visible.values())!=[36,37,39,40]:raise ValueError(visible)
    for (p,j),i in zip(visible.items(),edges['hud'][:-1],strict=True):add(4,'counter',j,i,p)
    add(4,'life',1,edges['life'][0],fourth['frame'])
    # Exclude the two overlapping first flashes as in keep_audit.
    flashes,losses=summon_edges(paths[2])
    shots=[e['frame'] for e in log if e['event']=='launch' and e['name']==UNIT]
    for j,(p,i) in enumerate(zip(shots[2:18],flashes,strict=True),3):
        add(4,'summon',j,i,p)
    hits=[e['frame'] for e in log if e['event']=='damage' and e['target']==UNIT and e['hp']>0 and 5258<=e['frame']<5508]
    for j,(p,i) in enumerate(zip(hits,losses,strict=True),1):add(4,'summon_hp',j,i,p)
    save(out,'late.csv',['clip','signal','ordinal','image','predicted_F','dp_F','dp_error',
                         'relative_F','relative_error'],rows)
    for clip in (3,4):
        subset=[r for r in rows if r[0]==clip]
        print(clip,len(subset),[(sum(abs(x[c])<=1 for x in subset),max(abs(x[c]) for x in subset))
                                for c in (6,8)])
    print([x for x in rows if abs(x[8])>1])

if __name__=='__main__':
    if len(sys.argv)!=5:raise SystemExit('out clip1 clip3 clip4')
    audit(Path(sys.argv[1]),list(map(Path,sys.argv[2:])))

