"""Measure the A18 lower right DP gauge with the g3/motion.py white-line rule."""
from ines_dp import Model
from utility import FILM,seven
import cv2,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def audit():
    p,obs=seven(18)
    actions=[r for r in obs if 0<r['t']<141.33 and r.get('event') is not None]
    v=cv2.VideoCapture(str(FILM/'G3A18/battle.mp4'))
    assert v.get(3)==1600 and v.get(4)==900
    rows=[]
    engines={}
    for m,f in [('start',None),('launch',None),('launch9',9)]:
        b=Model(dict(p,seed=0,model={'ines_s2_dp':'start' if m=='start' else 'launch','ines_s2_windup_f':f}))
        engines[m]=b
    i=-1
    for r in actions:
        while i<r['frame']:
            assert v.grab()
            i+=1
        ok,x=v.retrieve()
        assert ok
        width=int((x[677,1450:1600].min(1)>175).sum())
        row=dict(id=r['id'],t=r['t'],frame=i,px=width)
        for m,b in engines.items():
            assert b.run(500,pause=r['t'])==b
            px=round(150*b.rec.phase/800)
            row[m]=px
            row[m+'_error']=min(abs(px-width),150-abs(px-width))
        rows.append(row)
    v.release()
    return rows
if __name__=='__main__':
    rows=audit()
    (HERE/'gauge_a18.json').write_text(json.dumps(rows,indent=2),'utf8')
    for lo,hi in ((0,20),(20,85),(85,142)):
        a=[r for r in rows if lo<=r['t']<hi]
        print(lo,len(a),[sum(r[m+'_error'] for r in a)/len(a) for m in ('start','launch','launch9')])
