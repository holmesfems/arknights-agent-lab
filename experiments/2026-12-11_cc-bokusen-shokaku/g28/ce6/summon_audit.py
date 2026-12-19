"""Lane flashes annotated independently of combat. Input is optional for pixel verification."""
import csv,sys
from pathlib import Path
# Lane, game interval, reviewed onsets in original 1x and repeat 2x videos.
# Exclude ambiguous overlaps near Horn blasts, notably 1858 and 2693.
WINDOWS=[
 (2,200,440,[215.5,255,305.5,345,383.5,423],[216,255,306,345,384,422]),
 (1,490,680,[510,548.5,588,627,665.5],[510,549,587,626,666]),
 (2,1620,1700,[1641.5,1681],[1641,1681]),
 (1,1710,1870,[1733,1771.5,1811,1849.5],[1732,1771,1811,1850]),
 (2,1800,1840,[1821.5],[1821]),
 (2,1880,1950,[1899.5,1939],[1900,1939]),
 (1,1890,2010,[1913,1951.5,1991],[1912,1951,1991]),
 (1,2130,2360,[2151,2189.5,2229,2268,2307,2345.5],[2151,2190,2229,2267,2306,2346]),
 (2,2130,2360,[2151.5,2191,2229.5,2269,2307.5,2347],[2151,2191,2230,2269,2307,2346]),
 (1,2710,2900,[2733,2772,2810.5,2850,2888.5],[2732,2771,2811,2850,2889]),
 (2,2710,2900,[2733.5,2773,2812,2850.5,2890],[2734,2772,2811,2851,2890])]

def verify(path,repeat):
    import cv2 as cv
    v=cv.VideoCapture(str(path))
    origin,step=(891,1) if repeat else (480,2)
    try:
        if (v.get(3),v.get(4))!=(1920,1080) or abs(v.get(5)-60)>.01:raise ValueError('1080p60 required')
        checks={}
        for y,_,_,a,b in WINDOWS:
            for f in b if repeat else a:
                idx=int(origin+step*f)
                for i in [idx-1,idx]:checks.setdefault(i,[]).append((y,i==idx))
        for i in range(max(checks)+1):
            if not v.grab():raise EOFError(i)
            if i not in checks:continue
            m=v.retrieve()[1]
            for y,on in checks[i]:
                top=275 if y==1 else 415
                light=cv.cvtColor(m[top:top+120,1080:1310],cv.COLOR_BGR2GRAY)
                if (cv.countNonZero(cv.compare(light,241,cv.CMP_GE))>=400)!=on:
                    raise ValueError(('check flash',i,y))
    finally:v.release()

def samples(log,repeat=False):
    for y,start,end,a,b in WINDOWS:
        name=f'soul1@(4, {y})'
        seq=[x for x in log if x['event']=='launch' and x['name']==name and start<=x['frame']<end]
        for i,(f,x) in enumerate(zip(b if repeat else a,seq,strict=True),1):
            yield ('summon_flash',i,name,f,x['frame'],x['target'],1,'melee')

if __name__=='__main__':
    from combat import CE
    from event_audit import summary
    if len(sys.argv)>2:
        verify(sys.argv[2],False)
        verify(sys.argv[3],True)
    logs=[CE(horn_cycle=b).run_frames()['log'] for b in [False,True]]
    with Path(sys.argv[1]).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['speed','video','measured','unit','v5','error5','v6','error6','predicted_target'])
        for rep in [False,True]:
            old,new=[list(samples(l,rep)) for l in logs]
            print(1+rep,summary(old),summary(new))
            for a,b in zip(old,new,strict=True):
                f=b[3]
                w.writerow([1+rep,int(f+891 if rep else 2*f+480),f,b[2],a[4],a[4]-f,b[4],b[4]-f,b[5]])

