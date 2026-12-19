"""Extract 1080p60 HUD and FX edges before manual takeover, without model inputs."""
from pathlib import Path
import csv,sys,json
import cv2 as cv
import numpy as np

def extract(path):
    v=cv.VideoCapture(str(path))
    if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError('expected 1080p60')
    old={}
    edges={k:[] for k in ('speed','counter','dp','muzzle','blast','lower','staff','ammo')}
    try:
        for i in range(10704):
            ok,m=v.read()
            if not ok:raise EOFError(i)
            for key,roi,limit in [('speed',m[39:90,1600:1680,1],110),('counter',m[22:68,800:910,1],45),('dp',m[742:805,1798:1918,1],200)]:
                mask=roi>165
                if key in old and np.count_nonzero(mask!=old[key])>limit:edges[key].append(i)
                old[key]=mask
            b,g,r=m[549:552,652:777].mean(0).T
            ammo=np.count_nonzero((r>140)&(r>g*1.2)&(r>b*2))
            if abs(ammo-old.get('ammo',ammo))>12:edges['ammo'].append(i)
            old['ammo']=ammo
            grey=cv.cvtColor(m[215:725,740:1570],cv.COLOR_BGR2GRAY)
            for key,patch,limit in [('muzzle',grey[60:270,:130]>=241,500),('blast',grey[:,190:]>=241,9000),
                    ('lower',grey[360:,190:]>=241,9000),('staff',m[625:720,940:1015].min(axis=2)>215,250)]:
                n=np.count_nonzero(patch)
                if old.get(key,n)<limit<=n:edges[key].append(i)
                old[key]=n
    finally:v.release()
    return edges

# Reviewed false positives in 18-52-08. FX overlays, reloads, and repeated
# threshold crossings are excluded only here, never in the battle model.
def observations(edges):
    if edges['speed'][:2]!=[1128,1911]:raise ValueError('check speed transitions')
    dp=[i for i in edges['dp'] if i>=1963 and i not in (3303,4501,9623,10591)]
    if dp!=list(range(1963,10604,180)):raise ValueError(dp)
    def keep(k,exclude):
        return [i for i in edges[k] if i>=1200 and i not in exclude]
    impact=keep('blast',{2069,3464,6123,7833,7868,9073,10693})
    if 7841 not in edges['lower']:raise ValueError('volley hidden')
    impact=sorted(impact+[7841])
    return dict(counter=keep('counter',set()),muzzle=keep('muzzle',{3398,7753,7798}),
                blast=impact,staff=keep('staff',{7868}),ammo=keep('ammo',{2163,3351,6293,7594,9557,10681}))

def score(edges,out,*,log=None,relative_shift=-2):
    from holdout import prefix
    from repeat import COUNTERS
    from statistics import median
    obs=observations(edges)
    heading='v7_F' if log is None else 'predicted_F'
    if log is None:log=prefix(1)[0].run_frames()['log']
    shots=[e for e in log if e['event']=='launch' and e['name']=='horn']
    times=lambda kind,name:[e['frame'] for e in log if e['event'] in kind and e.get('name')==name]
    pred=dict(counter=[e['frame'] for e in log if e['event']=='kill' and e['count'] in COUNTERS[:-2]],
        muzzle=[e['frame'] for e in shots[:46]],blast=times(('impact','ground_impact'),'horn')[:45],
        staff=times(('launch',),'ling'),ammo=[])
    active=False
    for e in log:
        if e.get('name')!='horn' or e['frame']>5180:continue
        if e['event'] in ('skill','stop'):active=e['event']=='skill'
        elif active and e['event']=='launch':pred['ammo'].append(e['frame'])
    rows=[]
    def frame(i):return i-1128 if i<1916 else (i-343)/2
    # Sensitivity only. Separate 2x recording has +1F on passive DP from
    # tick 360 onward. Preserve raw scores, including all outliers.
    def alt(i):return frame(i)-(relative_shift/2 if i>=1916 else 0)
    for k,indices in obs.items():
        if len(indices)!=len(pred[k]):raise ValueError((k,len(indices),len(pred[k]),indices))
        errors=[]
        for n,(i,p) in enumerate(zip(indices,pred[k],strict=True),1):
            f=frame(i)
            rows.append((i,k,n,f,p,p-f,alt(i),p-alt(i)))
            errors.append(abs(p-f))
        print(k,sum(x<=1 for x in errors),len(errors),median(errors),max(errors))
    for n,(a,b) in enumerate(zip(obs['muzzle'][:45],obs['blast'],strict=True),1):
        if not a<b<obs['muzzle'][n]:raise ValueError((n,a,b))
        duration=frame(b)-frame(a)
        model=pred['blast'][n-1]-pred['muzzle'][n-1]
        rows.append((b,'flight',n,duration,model,model-duration,alt(b)-alt(a),model-alt(b)+alt(a)))
    with (out/'pre_takeover.csv').open('w',newline='',encoding='utf-8-sig') as fp:
        csv.writer(fp).writerows([['video','signal','ordinal','observed_F',heading,'error_F','alt_F','alt_error_F'],*sorted(rows)])
    return rows

if __name__=='__main__':
    folder=Path(sys.argv[2])
    folder.mkdir(parents=True,exist_ok=True)
    edges=extract(sys.argv[1])
    (folder/'edges.json').write_text(json.dumps(edges),encoding='utf8')
    score(edges,folder)


