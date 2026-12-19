"""Run50 60fps HUD measurements. No changes to the simulated trajectory."""
import json,sys
import cv2 as cv
import numpy as np
from goal5_run50 import DEST,read,dump
from align import read_fill

# Windows with a visible bar, chosen by reviewing the supplied recording.
AIR=[(2602,2624),(2854,2899),(2910,2950),(2966,3005),(3247,3292),
     (3410,3454),(3466,3509),(3520,3568),(3575,3622),(3633,3660)]
GROUND=[(3740,3752,650),(3754,3768,638),(3771,3783,620),(4014,4042,596),
        (4045,4058,594),(4060,4075,594),(4081,4095,596),(4190,4205,596),
        (4230,4266,596),(4290,4306,588)]
PANELS=[3458,3535,3759,3776,4049,4065,4210,4233,4278,4305,4312,4313]

def ground(f,y):
    # Reject map strokes and bars not on the selected lane.
    b,g,r=f[y-18:y+22,945:1270].astype(int).transpose(2,0,1)
    mask=(r-b>65)&(r>120)&(g>42)&(g<150)&(r-g>48)
    stats=cv.connectedComponentsWithStats(mask.astype('uint8'))[2][1:]
    widths=[int(w) for _,top,w,h,k in stats if 9<=w<=107 and 3<=h<=12
            and abs(top-18)<=(16 if y>600 else 8) and k>w*2.9]
    return max(widths,default=None)

def air(f):
    b,_,r=f[502:508,1566:1675].astype(int).transpose(2,0,1)
    diff=np.median(r-b,axis=0)
    return [int(np.count_nonzero(diff[92:104]>th))+92 for th in (65,75,90)]

def crosscheck():
    from air_film import S,FILM,csv,read_rows,bars
    data={}
    for k in S:
        key='G3S'+str(k)
        p=FILM/key
        v=cv.VideoCapture(str(p/'battle.mp4'))
        with (p/'battle.frames.csv').open() as h:
            times=np.array([float(r['elapsed_sec']) for r in csv.DictReader(h)])
        steps={r['id'][:4]:r for r in read_rows(key)}
        data[key]=[]
        for s,dt in [('s015',.48),('s015',3.2),('s019',3.92),('s024',.6)]:
            i=int(np.searchsorted(times,steps[s]['wall_s']+dt))
            v.set(1,i)
            ok,f=v.read()
            if not ok:raise ValueError((key,i))
            data[key].append(dict(frame=i,bars=bars(f)))
        v.release()
    dump('damage_crosscheck.json',data)

def main(path):
    cap=cv.VideoCapture(path)
    if (cap.get(5),cap.get(3),cap.get(4))!=(60,1920,1080):raise ValueError(path)
    cache={}
    def frame(i):
        if i not in cache:
            cap.set(1,i)
            ok,f=cap.read()
            if not ok:raise ValueError(i)
            cache[i]=f
        return cache[i]
    def clock(i):
        if 4056<=i<=4176:return round(20+(i-4055)/60,3)
        return round(float(read_fill(cv.resize(frame(i),(1600,900))[:,:,::-1],int(i>4176))),3)
    def measure(windows,func):
        results=[]
        for a,z,*extra in windows:
            cap.set(1,a)
            data=[]
            for j in range(a,z):
                ok,f=cap.read()
                if not ok:raise ValueError(j)
                width=func(f,*extra)
                if width is not None:data.append(width)
            results.append(dict(frames=[a,z-1],n=len(data),px=np.median(data,axis=0).tolist(),t=clock((a+z)//2)))
        return results
    upper=measure(AIR,air)
    walker=measure(GROUND,ground)
    tiles=[]
    for i in PANELS:
        f=frame(i)
        tile=cv.resize(f[215:885,850:1420],(320,376))
        tile=cv.copyMakeBorder(tile,36,0,0,0,cv.BORDER_CONSTANT)
        tile[:36,:88]=cv.resize(f[18:73,805:934],(88,36))
        cv.putText(tile,f'f{i}  ~{clock(i):.2f}s',(92,24),0,.59,(0,255,255))
        tiles.append(tile)
    assert cv.imwrite(str(DEST/'damage_ground.jpg'),np.vstack([np.hstack(tiles[i:i+4]) for i in range(0,12,4)]))
    strips=[]
    for n,(a,z) in enumerate(AIR):
        j=(a+z)//2
        im=cv.resize(frame(j)[495:517,1550:1690],(700,88),interpolation=cv.INTER_NEAREST)
        for x in [1566,1664,1666,1668]:
            cv.line(im,((x-1550)*5,58),((x-1550)*5,85),(0,255,255),1)
        cv.putText(im,f'f{j}  +{n} hits',(2,19),0,.58,(0,255,255))
        strips.append(im)
    assert cv.imwrite(str(DEST/'damage_air.png'),np.vstack(strips))
    cap.release()
    # Keep the original pre-cooperation budget reproducible.
    from goal5_run50 import replay
    events=replay(('deployment',0,False,True,0,dict(ash_line=False,defense_order='percent_first')))['events']
    hits=[e for e in events if e['event']=='hit' and e['target']==4 and e['t']<=24.259]
    kinds={n:round(sum(e['amount'] for e in hits if e['source']==n),2) for n in {e['source'] for e in hits}}
    total=sum(kinds.values())
    # Fixed-log sensitivity only. Assume the first four pass before absorption.
    high=(653-350)*.4*1.3
    low=653*.05*.4*1.3
    budget=dict(r7=round(3500-total,2),extra_only=round(3500-total-4*high-2*low,2),
                fragile_only=round(3500-total*1.3,2),both=round(3500-total*1.3-4*high-2*low,2))
    result=dict(air=upper,ground=walker,per_hit=[round((upper[0]['px'][i]-upper[-1]['px'][i])*12000/104/9,2) for i in range(3)],
        hits=hits,sums=kinds,remaining=budget)
    dump('damage.json',result)
    print(upper,walker,result['per_hit'],budget)
if __name__=='__main__':
    if '--crosscheck' in sys.argv:
        crosscheck()
    else:
        main(sys.argv[1] if len(sys.argv)>1 else 'F:/home/videos/2026-12-11 19-09-12.mp4')
