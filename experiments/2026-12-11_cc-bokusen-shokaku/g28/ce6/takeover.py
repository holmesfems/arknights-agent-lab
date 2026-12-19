"""60fps CE-6 takeover recording. Reads frozen predictions without replacing them."""
import sys,csv,json
from pathlib import Path
from statistics import median
import cv2 as cv
import numpy as np
from holdout import predict

def health_columns(strip,contrast=50):
    # On damage the depleted part briefly turns white. Blue alone counts
    # that transition as unlost HP. Require a cyan majority in each column.
    b,g,r=strip.astype(np.int16).transpose(2,0,1)
    return ((b>r+contrast)&(b>153)&(g>r+22)).sum(axis=0)>=3

def extract(path,*,legacy_blue=False):
    v=cv.VideoCapture(str(path))
    if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError('expected 1080p60')
    v.set(1,11000)
    old={}
    out={k:[] for k in ('dp','counter','life','ammo','bass','horn','foe')}
    try:
        for i in range(11000,12320):
            ok,m=v.read()
            if not ok:raise EOFError(i)
            for key,roi,limit in [('counter',m[22:68,800:910,1],45),
                    ('dp',m[742:805,1798:1918,1],200),('life',m[20:69,1115:1175,2],120)]:
                mask=roi>165
                if key in old and np.count_nonzero(mask!=old[key])>limit:out[key].append(i)
                old[key]=mask
            # Fixed HUD rows from reviewed recording. The shield obscures
            # the HP bar until the S2 loop finishes.
            for k,y,x,l,delta in [('ammo',549,656,126,7),('foe',548,776,28,4),
                                 ('bass',412,1283,126,12),('horn',540,656,126,1)]:
                if (k=='foe' and i<11695 or k=='bass' and i>11303 or
                        k=='horn' and i<11730 or k=='ammo' and i>=11700):continue
                b,g,r=m[y,x:x+l].T.astype(int)
                mask=(r>b+55)&(r>140)&(g<155)
                if k=='bass':mask=(b>r+40)&(b>153)&(g>r+22)
                if k=='horn':mask=b>153 if legacy_blue else health_columns(m[y:y+4,x:x+l])
                n=int(mask.sum())
                if k not in old:old[k]=n
                elif abs(n-old[k])>delta:
                    out[k].append(i)
                    old[k]=n
    finally:v.release()
    # HUD counts resolved enemies, including the leak. Score that only once.
    if out['counter'][-1:]!=out['life'] or len(out['life'])!=1:raise ValueError(out)
    out['counter'].pop()
    return out

def table(s):
    events=s['events']
    def times(kind,**kw):
        return [e['frame'] for e in events if e['event']==kind and
                all(e.get(k)==v for k,v in kw.items())]
    shots=times('launch',name='horn')
    return dict(ammo=shots[-8:-3],bass=times('damage',target='baslin')[1:],
        horn=times('damage',target='horn'),foe=shots[-3:],
        counter=[times('kill',count=n)[0] for n in [38,39,40]],life=times('leak'))

def audit(path,folder):
    obs=extract(path)
    # DP 11 -> 12 through 17 -> 18. Use only passive DP, no combat anchors.
    offsets=[i-2*f for i,f in zip(obs.pop('dp'),range(5220,5761,90),strict=True)]
    origin=median(offsets)
    if max(offsets)-min(offsets)>2:raise ValueError(offsets)
    forecast=json.loads((folder/'forecast.json').read_text('utf8'))['scenarios'][1]
    if json.loads(json.dumps(predict(1,reset_on_empty=False,summon_compression=False)))!=forecast:
        raise ValueError('v6 prediction changed')
    before,after=table(forecast),table(predict(1,summon_compression=False))
    # v6 predicts a fourth hit on Horn after the observed enemy death.
    # Keep unmatched predictions separate from the timing distribution.
    extras=[]
    for model,series in [('v6',before),('v7',after)]:
        if len(series['horn'])>len(obs['horn']):
            extras.extend([model,'horn',f] for f in series['horn'][len(obs['horn']):])
            series['horn']=series['horn'][:len(obs['horn'])]
    with (folder/'extra.csv').open('w',newline='',encoding='utf-8-sig') as fp:
        csv.writer(fp).writerows([['model','signal','predicted_F'],*extras])
    rows=[]
    for k,indices in obs.items():
        for i,a,b in zip(indices,before[k],after[k],strict=True):
            f=(i-origin)/2
            rows.append([k,i,f,a,a-f,b,b-f])
    rows.sort(key=lambda row:row[1])
    with (folder/'takeover.csv').open('w',newline='',encoding='utf-8-sig') as fp:
        writer=csv.writer(fp)
        writer.writerow(['signal','video','observed_F','v6_F','v6_error','v7_F','v7_error'])
        writer.writerows(rows)
    print('DP offsets',offsets,'within 1F',*[sum(abs(r[j])<=1 for r in rows) for j in (4,6)],'of',len(rows))
if __name__=='__main__':audit(sys.argv[1],Path(sys.argv[2]))

