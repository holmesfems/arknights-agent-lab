"""Ling staff animation onsets, kept separate from projectile launch time."""
import csv,sys
from pathlib import Path

# From a fixed patch around the staff. The 2x S1 clip often flashes after
# projectile travel has begun. Do not use this signal to delay the damage.
STAFF=[
 [1504.5,2690.5,2738.5,2787,2835,2883,2930.5,3292,3340,3388,3435.5,3483.5,
  3532,3715.5,4267,4314.5,4362.5,4411,4459,4507,4554.5,4602.5,4651,4699,
  4741,4772.5,4804.5,4837,5047,5079,5111,5142.5,5174.5],
 [1505,2691,2739,2786,2835,2882,2931,3291,3340,3387,3436,3484,3531,3716,4266,
  4315,4362,4411,4459,4506,4555,4602,4651,4699,4746,4779,4811,4842,5052,
  5085,5116,5149,5181]]

def verify(path,repeat):
    import cv2 as cv
    import numpy as np
    v=cv.VideoCapture(str(path))
    try:
        if (v.get(3),v.get(4))!=(1920,1080) or abs(v.get(5)-60)>.01:raise ValueError('1080p60 required')
        indices={int(891+f if repeat else 480+2*f) for f in STAFF[repeat]}
        for i in range(max(indices)+1):
            if not v.grab():raise EOFError(i)
            if i not in indices and i+1 not in indices:continue
            bright=np.count_nonzero(v.retrieve()[1][625:720,940:1015].min(axis=2)>215)
            if (i in indices)!=(bright>=250):raise ValueError(('staff',i,bright))
        print('staff edges verified',len(indices),path)
    finally:v.release()

def samples(repeat,current):
    from combat import CE
    log=CE(horn_cycle=current).run_frames()['log']
    shots=[e for e in log if e['event']=='launch' and e['name']=='ling']
    for i,(e,f) in enumerate(zip(shots,STAFF[repeat],strict=True),1):
        yield ('normal_staff' if i<=24 else 's1_staff',i,'ling',f,e['frame'],e['target'],1,'animation')

if __name__=='__main__':
    from event_audit import summary
    if len(sys.argv)>2:
        for rep,path in enumerate(sys.argv[2:]):verify(path,rep)
    with Path(sys.argv[1]).open('w',encoding='utf-8-sig',newline='') as fp:
        writer=csv.writer(fp)
        writer.writerow(['speed','shot','signal','observed','v5','error5','v6','error6'])
        for rep in [False,True]:
            a,b=[list(samples(rep,now)) for now in [False,True]]
            print(rep,summary(a),summary(b))
            for x,y in zip(a,b,strict=True):
                writer.writerow([1+rep,x[1],x[0],x[3],x[4],x[4]-x[3],y[4],y[4]-y[3]])

