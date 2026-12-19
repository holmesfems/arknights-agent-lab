"""CE-6 muzzle, ammunition and impact observations. No combat imports during extraction."""
import csv,json,sys
from pathlib import Path
from flash import observations

# Reviewed 2x HUD and brightness transitions. Indices are game frames after video #891.
EARLY=[166,251,336,421,506,591,676,761,846,920,1224,1332,1417,1502,1537,
       1591,1676,1761,1846,1931,2016,2101,2186,2271,2356,2591,2676,2761,2846,
       3285,3370,3455,3540,3625,3710,3737,4262,4334,4405,4476,4546,4862,4934,
       5005,5096,5167,5206]
IMPACT=[186,262,347,432,519,604,687,777,859,934,1245,1351,1437,1524,1546,1611,
        1686,1772,1857,1941,2027,2120,2199,2281,2366,2614,2692,2774,2859,3306,
        3384,3466,3552,3637,3722,3750,4286,4351,4417,4486,4556,4886,4951,5017,
        5121,5187,5219]
AMMO=[921,1225,1334,1419,1504,1537,3286,3371,3456,3541,3626,3711,3737,4864,
      4935,5006,5098,5169,5206]

def reviewed(repeat):
    ammo=iter(AMMO)
    for i,((group,t,u),early,impact) in enumerate(zip(observations(),EARLY,IMPACT,strict=True),1):
        consume=next(ammo) if group in ('S2','volley') else None
        if not repeat:
            early,impact=t,u
            if consume is not None:consume=t
        yield i,group,early,consume,impact
    if next(ammo,None) is not None:raise ValueError('extra ammo observation')

def verify(path,repeat):
    import cv2 as cv
    import numpy as np
    checks={}
    def add(f,kind):
        i=int(891+f if repeat else 480+2*f)
        checks.setdefault(i,[]).append(kind)
    for i,group,early,consume,impact in reviewed(repeat):
        add(early,'strong' if repeat and group=='volley' else 'early')
        # Middle volley overlaps another effect above the impact lane.
        add(impact,'lower' if i==36 else 'blast')
        if consume is not None:
            add(consume,'ammo')
            if repeat:add(consume,'strong')
    v=cv.VideoCapture(str(path))
    try:
        if (v.get(3),v.get(4))!=(1920,1080) or abs(v.get(5)-60)>.01:raise ValueError('expected 1080p60')
        rois={'early':(275,485,740,870,500),'strong':(275,485,740,870,5000),
              'blast':(215,725,930,1570,9000),'lower':(575,725,930,1570,9000)}
        def value(m,k):
            if k=='ammo':
                b,g,r=m[549:552,652:777].mean(0).T
                return int(np.count_nonzero((r>140)&(r>g*1.2)&(r>b*2)))
            t,b,l,r,n=rois[k]
            return int(np.count_nonzero(cv.cvtColor(m[t:b,l:r],cv.COLOR_BGR2GRAY)>=241))
        prev=None
        for i in range(max(checks)+1):
            if not v.grab():raise EOFError(i)
            if i not in checks and i+1 not in checks:continue
            m=v.retrieve()[1]
            for kind in checks.get(i,()):
                a,b=value(prev,kind),value(m,kind)
                ok=abs(b-a)>12 if kind=='ammo' else a<rois[kind][-1]<=b
                if not ok:raise ValueError((i,kind,a,b))
            prev=m
        print('verified',path,sum(map(len,checks.values())))
    finally:v.release()

def samples(repeat,**opts):
    from event_audit import samples as original
    data=list(original(**opts))
    launches=[x for x in data if x[0]=='horn_launch']
    impacts=[x for x in data if x[0]=='horn_impact']
    for (i,group,early,ammo,impact),a,b in zip(reviewed(repeat),launches,impacts,strict=True):
        if (a[6]>1)!=(group=='volley'):raise ValueError(('volley ordinal',i))
        for key,ref,pred in [('launch',early,a[4]),('impact',impact,b[4]),
                             ('flight',impact-early,None if b[4] is None else b[4]-a[4])]:
            yield (key,i,group,ref,pred,*a[5:])
        if ammo is not None:
            yield ('ammo',i,group,ammo,a[4],*a[5:])
            yield ('after_ammo',i,group,impact-ammo,None if b[4] is None else b[4]-a[4],*a[5:])

def report(out):
    from event_audit import summary
    out.mkdir(exist_ok=True,parents=True)
    metrics={}
    with (out/'horn.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['speed','event','shot','mode','reference_F','v5','error5','v6','error6','target5','target6'])
        for rep in [False,True]:
            old,new=[list(samples(rep,horn_cycle=b)) for b in [False,True]]
            metrics[str(1+rep)]={'v5':summary(old),'v6':summary(new)}
            for a,b in zip(old,new,strict=True):
                if a[:4]!=b[:4]:raise ValueError('ordinal')
                w.writerow([1+rep,*a[:4],a[4],a[4]-a[3],b[4],b[4]-b[3],a[5],b[5]])
    (out/'horn.json').write_text(json.dumps(metrics,indent=1),'utf8')

if __name__=='__main__':
    if len(sys.argv)>2:
        verify(sys.argv[2],False)
        verify(sys.argv[3],True)
    report(Path(sys.argv[1]))

