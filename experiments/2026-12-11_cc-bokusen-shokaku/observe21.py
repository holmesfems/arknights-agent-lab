"""Extract transition frames from a recorded JP attempt. No game input."""
from pathlib import Path
import json,cv2,numpy as np,sys
from play import ROOT, state_detect,gauge,Runner
def timeline(name,first,last,cycle,step=2):
    base=ROOT/'tmp/cc/film'/('V8JP'+name)
    log=[json.loads(s) for s in (base/'index.jsonl').read_text(encoding='utf8').splitlines()]
    pts={x['id']:round(x['wall_s']*30) for x in log}
    v=cv2.VideoCapture(str(base/'battle.mp4'))
    p=json.loads((ROOT/'knowledge/profiles/mumu-cn.json').read_text(encoding='utf8'))
    row=0
    def anchor(n):return pts[n] if isinstance(n,str) else n
    lo,hi=anchor(first),anchor(last)
    v.set(1,lo)
    seq=[]
    for n in range(lo,hi+1):
        if not v.grab():break
        if (n-lo)%step:continue
        raw=v.retrieve()[1][:,:,::-1].copy()
        s=state_detect.detect_state(raw,p,with_cards=False,fields=['cost','enemies'])
        if s.get('scene') not in ('battle_running','battle_paused') or s.get('cost') is None:continue
        c=s['cost']
        strip=raw[633:655,1521:1538,:3].min(axis=2)>175
        if 0<c<10 and (strip[7:15].mean(axis=1)>.85).sum()>=2 and strip[:5].mean()<.15 and strip[-5:].mean()<.15:c=-c
        t=round(gauge.read_fill(raw,cycle),3)
        seq.append((n,t,c,(s.get('enemies')or [None])[0]))
    v.release()
    return seq
def changes(seq):
    out=[]
    for i,v in enumerate(seq):
        if i and seq[i-1][2:]==v[2:]:continue
        if i+1<len(seq) and seq[i+1][2:]!=v[2:]:continue
        out.append(v)
    return out
if __name__=='__main__':
    sample=sys.argv[1]if len(sys.argv)>1 else '20'
    for first,last,cy in [('ines_s2','ash_leave',1),('ines3','third',2),('ines4','ines_end',3)]:
        seq=timeline(sample,first,last,cy,3)
        print(first,changes(seq))
