"""Reconstruct observed first casts from gauge bounds. Never modify prospective plans."""
from model import OUT,Model,r6,sys,json
from copy import deepcopy
from statistics import median
from math import isfinite,ceil,floor
sys.path[:0]=[str(OUT.parent/'g5'),str(OUT.parent)]
from archive import archive,FILM
from gauge import read_fill
import cv2 as cv

STEP=38/555
HZ=30
DEST=OUT/'observed'

def gauge(o):
    # Stable HUD immediately preceding the recorder's post-action checkpoint.
    cycle=floor((o['t']+18)/40)
    if not 0.5<o['t']-(cycle*40-18)<37.5 or not o['frame'] or o['frame']<12:
        return None
    v=cv.VideoCapture(str(FILM/o['part']/'battle.mp4'))
    try:
        v.set(1,o['frame']-12)
        readings=[]
        for i in range(9):
            ok,im=v.read()
            if not ok: return None
            val=float(read_fill(im[:,:,::-1],cycle))
            if isfinite(val): readings.append(val)
        if len(readings)<7 or max(readings)-min(readings)>STEP+.0001: return None
        x=median(readings)
        return x if abs(x-o['t'])<=2*STEP else None
    finally:
        v.release()

def fit(a,b,x,y,seconds):
    """Nearest logged 30Hz pair in the two quantization bins, subject to READY."""
    if x is None or y is None: return None
    def ticks(v):
        return range(ceil((v-STEP/2)*HZ),floor((v+STEP/2)*HZ)+1)
    pairs=[(i,j) for i in ticks(x) for j in ticks(y) if j-i>=round(seconds*HZ)]
    if not pairs: return None
    i,j=min(pairs,key=lambda p:(p[0]/HZ-a)**2+(p[1]/HZ-b)**2)
    return round(i/HZ,7),round(j/HZ,7)

def reconstruct(plan,log,focus):
    result=deepcopy(plan)
    model=Model(plan)
    obs={o['event']:o for o in log['stream'] if 'event' in o}
    pending={}
    audit=[]
    for i,e in enumerate(plan['events']):
        n=e.get('name')
        if n!=focus: continue
        if e['op']=='deploy': pending[n]=i
        if e['op']=='retreat': pending.pop(n,None)
        if e['op']!='skill' or n not in pending: continue
        j=pending.pop(n)
        p=model.spec[n][0]
        if p.get('recovery')!='natural' or p.get('job')=='先鋒': continue
        if obs[i]['sp'] is not True or obs[j]['status']!='logged' or obs[i]['status']!='logged': continue
        a,b=plan['events'][j]['t'],e['t']
        x,y=gauge(obs[j]),gauge(obs[i])
        need=p['need']-p['initial']
        pair=fit(a,b,x,y,need)
        row=dict(name=n,indices=[j,i],raw=[a,b],gauge=[x,y],ready=True,
                 frames=[[obs[k]['part'],obs[k]['frame']] for k in (j,i)],
                 required=need,missing=round(max(0,need-(b-a)),4),aligned=None)
        audit.append(row)
        if pair is None or b-a>=need-1e-6: continue
        times=[v['t'] for v in result['events']]
        times[j],times[i]=pair
        if sorted(times)!=times: continue
        result['events'][j]['t'],result['events'][i]['t']=pair
        row['aligned']=pair
    return result,audit

def write(name,data):
    DEST.mkdir(exist_ok=True)
    (DEST/name).write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n','utf8')

def process(n):
    p,l=archive(n)
    q,audit=reconstruct(p,l,'マントラ')
    if not audit: raise ValueError('No observed deployment and first cast')
    write(n+'.json',q)
    print(n,audit[0]['raw'],audit[0]['gauge'],audit[0]['aligned'])
    return dict(audit=audit,sources=l['parts'],last=l['stream'][-1]['t'])

if __name__=='__main__':
    names=sys.argv[1:] or ['G3A14','G3A15','G3A16','G3A18','G3A19','G3A20']
    for n in names: write(n+'.audit.json',process(n))

