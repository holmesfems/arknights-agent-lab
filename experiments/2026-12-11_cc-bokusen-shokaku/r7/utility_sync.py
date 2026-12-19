"""Retrospective clock audit. Never use observed readiness for prospective runs."""
from utility import A, archive, Model, redirect_stdout, StringIO, OUT, r6
from align import reconstruct, STEP, HZ
from math import ceil,floor

def replay(plan,end):
    b=Model(dict(plan,seed=0))
    result=b.run(end)
    return dict(done=b.done,stop=b.t,kills=b.kills,outcome=result['outcome'],
                error=b.errors[:1],slots=b.slots(),
                cages={n:sorted(u['caught']) for n,u in b.units.items() if 'caught' in u},
                bursts=[x for x in b.log if x['event']=='burst' and x['t']>=b.t-10])

def bounds(x,y):
    if x is None or y is None:return None
    def ticks(t):return ceil((t-STEP/2)*HZ),floor((t+STEP/2)*HZ)
    a,b=ticks(x)
    c,d=ticks(y)
    return [c-b,d-a]

def compare(name):
    with redirect_stdout(StringIO()):
        plan,log=archive(name)
    aligned,audit=reconstruct(plan,log,'マントラ')
    for row in audit:
        row['possible_frames_without_ready']=bounds(*row['gauge'])
    end=log['stream'][-1]['t']
    before=replay(plan,end)
    after=replay(aligned,end)
    last=next((o for o in reversed(log['stream']) if o['t']<=after['stop']+1e-5 and o.get('life')==1),None)
    return dict(audit=audit,raw=before,aligned=after,
                observed={k:last.get(k) for k in ('id','t','frame','kills','slots','status')} if last else None)

if __name__=='__main__':
    data={'G3A'+str(k):compare('G3A'+str(k)) for k in A}
    import cv2 as cv
    import numpy as np
    from archive import FILM
    panels=[]
    for k in (53,54):
        cap=cv.VideoCapture(str(FILM/f'G3A{k}'/'battle.mp4'))
        cap.set(1,6285)
        ok,img=cap.read()
        cap.release()
        if not ok: raise ValueError(k)
        panel=cv.resize(img,(800,450))
        cv.putText(panel,f'A{k} f6285',(15,430),0,.7,(0,255,255))
        panels.append(panel)
    assert cv.imwrite(str(OUT/'utility_cages.jpg'),np.vstack(panels))
    r6.save(OUT/'utility_gauge.json',data,True)
    for name,r in data.items(): print(name,r['raw']['done'],r['aligned'],r['observed'])
