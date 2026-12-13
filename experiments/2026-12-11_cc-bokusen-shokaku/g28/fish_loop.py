"""Trial 2. Local path tests and optional 60 fps frame audit. No game controls."""
import json,sys
from pathlib import Path
import replay,regress
out=Path(__file__).parent
A,B,C,D,E,X=(3,1),(3,2),(4,2),(4,3),(5,3),(3,3)
def board(mountain):
    r=regress.Rules()
    r.setUp()
    r.s.glyphs[E]='Empty'
    r.s.walls=frozenset([(6,0)] if mountain else [])
    return r

def single(mountain):
    r=board(mountain)
    e=r.add(1,pos=E)
    r.s._dive(e,E,0)
    route=[E]
    for i in range(8):
        if i==3:r.s.glyphs[A]='Fortune'
        r.s._hop(e)
        route.append(e['pos'])
        if not e['hidden']:break
    return route

def three(retry):
    r=board(True)
    s=r.s
    s.glyphs[A]='Fortune'
    if retry:s.cfg['fish_contention']='wait'
    for n,q in enumerate([B,C,D],1):
        s._dive(r.add(n,pos=q),q,0)
    # Condition on C remaining occupied at the two exits. No inferred fish IDs.
    pair=[r.b.enemies[n] for n in (1,3)]
    for e in pair:s._hop(e)
    assert all(e['pos']==X and not e['hidden'] for e in pair)
    for f in range(1,106):
        for e in pair:s.move(e,4+f/30,1/30,1)
        s.tick(4+f/30,pair,[])
    return dict(speed=pair[0]['_speed'],events=s.events[3:],final=[(e['pos'],e['hidden']) for e in pair])

def audit(folder,mountain):
    import cv2 as cv,numpy as np
    file='2026-12-13 '+('22-13-12' if mountain else '22-11-17')+'.mp4'
    v=cv.VideoCapture(str(folder/file))
    assert v.isOpened() and (v.get(3),v.get(4),v.get(5))==(1920,1080,60)
    marks=([4132,4372,4612,4855,5135,5375,5615,5855,6095] if mountain
           else [4305,4545,4785,5028,5314,5554,5794,6034])
    start=marks[0]
    v.set(1,start)
    w=[]
    for f in range(start,marks[-1]+1):
        ok,im=v.read()
        assert ok
        w.append(np.median((im[811:816,1738:1920].min(2)>155).sum(1)))
    phase=np.rint(np.array(w)/6.25).astype(int)
    t=phase+30*np.cumsum(np.r_[False,np.diff(phase)<-15])
    ticks=[int(t[f-start]-t[0]) for f in marks]
    assert max(abs(np.diff(t)))<=2
    if mountain:
        panels=[]
        for f in [9419,9420,9422,9442,9518,9563,9630,9720]:
            v.set(1,f)
            p=v.read()[1][130:610,680:995].copy()
            cv.putText(p,f'v{f}  {f/60:.3f}s',(5,25),0,.64,(255,255,255),2,cv.LINE_AA)
            panels.append(p)
        cv.imwrite(str(out/'fish_loop.jpg'),np.vstack([np.hstack(panels[:4]),np.hstack(panels[4:])]))
    v.release()
    return dict(file=file,video_frames_0based=marks,events='EDCBCBCBC' if mountain else 'EDCBCDE-',relative_ticks=ticks)

if __name__=='__main__':
    replay.install(returns=False)
    assert single(False)==[E,D,C,B,C,D,E,(6,3)]
    assert single(True)==[E,D,C,B,C,B,C,B,C]
    data=dict(no_wall=single(False),wall=single(True),default=three(False),retry=three(True))
    if len(sys.argv)>1:
        data['clips']=[audit(Path(sys.argv[1]),m) for m in (False,True)]
        (out/'fish_loop.json').write_text(json.dumps(data,indent=2),'utf8')
    print(data)
