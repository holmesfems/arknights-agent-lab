"""Measure the 15->17 counter transition across the cage withdrawal."""
import sys
sys.path.insert(0,"g28/motion")
from viewer import panel,Path,json,f,simulate
from motion_clock import align
from bisect import bisect_left
import csv,cv2 as cv,numpy as np
import state_detect as hud

def transition(points,labels,n):
    i=next(i for i in range(1,len(labels)-2) if labels[i:i+3]==[n]*3)
    if labels[i-1]!=n-1:raise ValueError("Ambiguous counter transition")
    return dict(last=points[i-1][:2],first=points[i][:2])

def read(k):
    src=panel.FILM/k
    rows=[json.loads(s) for s in (src/"index.jsonl").read_text("utf-8-sig").splitlines()]
    with (src/"battle.frames.csv").open(encoding="utf-8-sig") as stream:
        wall=[float(row["elapsed_sec"]) for row in csv.DictReader(stream)]
    idx=next(j for j,r in enumerate(rows) if r["id"]=="release_middle")
    a,b=rows[idx:idx+2]
    assert a['enemies'][0]==15 and b['enemies'][0]==17
    cfg=hud.hud_config(json.loads((panel.ROOT/'knowledge/profiles/mumu-cn.json').read_text("utf8")))
    buttons=hud.load_templates(cfg.get('template_dir')).buttons
    video=cv.VideoCapture(str(src/'battle.mp4'))
    frames={}
    start=bisect_left(wall,a['wall_s'])
    try:
        video.set(1,start)
        for i in range(start,bisect_left(wall,b['wall_s'])):
            ok,im=video.read()
            assert ok and im.shape[:2]==(900,1600)
            scores=hud.match_button(cv.cvtColor(im,cv.COLOR_BGR2GRAY),cfg["boxes"]["pause_btn"],buttons,["btn_play","btn_pause"])
            if scores.get("btn_pause",0)<max(cfg["button_min_score"],scores.get("btn_play",0)):continue
            frames[i]=im[25:50,679:710].astype("float32").min(axis=2)
    finally:video.release()
    points=align([a,b],wall,sorted(frames))
    # Middle reference verified visually in the D02 recording, never used by battle.py.
    movie=cv.VideoCapture(str(panel.FILM/'D02/battle.mp4'))
    try:
        movie.set(1,6329)
        ok,im=movie.read()
        if not ok:raise ValueError("Missing reference frame")
        mid=im[25:50,679:710].astype("float32").min(axis=2)
    finally:movie.release()
    def median(group):
        return np.median([frames[x[1]] for x in group],axis=0)
    refs=np.stack([median(points[:3]),mid,median(points[-3:])])
    errors=np.array([np.abs(refs-frames[i]).mean(axis=(1,2)) for t,i,_ in points])
    labels=(errors.argmin(axis=1)+15).tolist()
    if sorted(set(labels))!=[15,16,17] or sorted(labels)!=labels:
        raise ValueError("Non-monotonic or missing transitions")
    return dict(transitions=[transition(points,labels,n) for n in (16,17)],
                frames=[[t,i,n,*[round(float(x),2) for x in row]]
                        for (t,i,_),n,row in zip(points,labels,errors)])

def first_difference(left,right,events):
    from itertools import zip_longest
    def selected(log):
        for e in log:
            if e["event"] in events:
                yield {key:e[key] for key in ("t","event","id","source","name","target","targets","ids","amount","delta","stone_pos") if key in e}
    for x,y in zip_longest(selected(left),selected(right)):
        if x!=y:return [x,y]
    return None

def compare(group,k):
    data=read(k)
    plan=f.plan_for(f.PANELS[group],k)
    data["predictions"]={}
    logs={}
    for mode in ("old","direct-retry","direct-capture","direct-tangent","direct-contact","direct-edge"):
        result=simulate(plan,126,mode)
        kills=[x for x in result["log"] if x["event"]=="kill" and x["id"]<len(f.battle.DATA["spawns"])]
        valid_until=min((x["t"] for x in result["errors"]),default=127)
        logs[mode]=[e for e in result["log"] if e["t"]<valid_until]
        pairs=[]
        for j,obs in enumerate(data["transitions"],15):
            kill=kills[j] if j<len(kills) and kills[j]["t"]<valid_until else None
            pairs.append(dict(kill=kill,error_F=round(30*(kill["t"]-obs["first"][0]),2) if kill else None))
        stones=[e for e in logs[mode] if e["event"] in ("stone","slow")]
        data["predictions"][mode]=dict(pairs=pairs,errors=result["errors"][:1],stones=stones)
    data["first_difference"]={}
    for a,b in (("direct-capture","direct-tangent"),("direct-tangent","direct-contact"),("direct-contact","direct-edge")):
        stop=min((e["t"] for m in (a,b) for e in data["predictions"][m]["errors"]),default=126.01)
        left,right=([e for e in logs[m] if e["t"]<stop] for m in (a,b))
        data["first_difference"][a+" -> "+b]=dict(before=stop,
            action=first_difference(left,right,{"attack","aim","launch_failed","cancel","block","burst","kill"}),
            effect=first_difference(left,right,{"hit","nerve","paralyze","capture"}))
    return data

if __name__=="__main__":
    data={}
    for group,k in zip(("development","validation","holdout"),("D02","D03","G01")):
        d=data[k]=compare(group,k)
        print(k,d["transitions"],{m:[p["error_F"] for p in v["pairs"]] for m,v in d["predictions"].items()})
    Path(sys.argv[1]).write_text(json.dumps(data,ensure_ascii=False,indent=1),"utf8")
