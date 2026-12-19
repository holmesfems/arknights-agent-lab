"""Offline validation of the first two cage HP bars and the 9->13 kill HUD."""
from viewer import f,panel,json,Path,sys
from motion_clock import recording
from modes import configure
import cv2 as cv
import numpy as np

def digits(im):
    return im[15:30,407:431].astype('float32').min(axis=2)

def observe(k):
    name=f"G3A{k:02}"
    folder=panel.OUT/name
    # Hand-checked 9,10,11,12,13 numerators, in this order.
    refs=np.stack([digits(cv.imread(str(panel.OUT/"G3A05"/f"{i}.jpg"))) for i in (4991,5190,5250,5394,5514)])
    clock=recording(panel,name)
    changes=[]
    prior=None
    kills={}
    run=[]
    for t,i,_ in clock:
        if not (79.8<t<88 or 95.8<t<107):continue
        im=cv.imread(str(folder/f"{i}.jpg"))
        if t<88:
            def blue(x,y):
                b,g,r=im[y,x:x+10].mean(0)
                return bool(b>155 and b>r+40)
            state=[blue(355,244),blue(542,147)]
            if state!=prior:changes.append([t,i,state])
            prior=state
        else:
            errors=np.abs(refs-digits(im)).mean(axis=(1,2))
            label=int(errors.argmin())+9
            if not run or run[-1][2]!=label or i!=run[-1][1]+1:run=[]
            run.append([t,i,label,round(float(errors.min()),2)])
            if len(run)==3 and label not in kills:kills[label]=run[0]
    return dict(frames=len(clock),bars=changes,hud=kills)

def simulate(k,dynamic):
    class Trial(f.Base):pass
    configure(Trial,"direct-retry")
    b=Trial(f.build(k),False)
    b.cfg=dict(b.cfg,dynamic_speed=dynamic)
    r=b.run(107,[],30)
    assert not r["errors"]
    kills=[e for e in r["log"] if e["event"]=="kill" and e["id"]<len(f.battle.DATA["spawns"])]
    hits=[e for e in r["log"] if e["event"]=="hit" and str(e["target"]).startswith("彷徨の檻")]
    return dict(kills=kills[8:13],cages=hits)

if __name__=="__main__":
    out={}
    for k in (3,4,5):
        video=observe(k)
        print(k,video,flush=True)
        out[k]=dict(video=video,standard=simulate(k,False),dynamic=simulate(k,True))
    Path(sys.argv[1]).write_text(json.dumps(out,ensure_ascii=False,indent=1),"utf8")
