import sys
sys.path.insert(0,'g28/motion')
from middle_counter import panel,f,Path,json,csv,bisect_left,hud,cv,np,align,transition
from modes import configure
from ready_replay import conditional
def window(k,action="mantra_s3",crop=None):
    src=panel.FILM/k
    rows=[json.loads(s) for s in (src/"index.jsonl").read_text("utf-8-sig").splitlines()]
    with (src/"battle.frames.csv").open(encoding="utf-8-sig") as stream:
        wall=[float(row["elapsed_sec"]) for row in csv.DictReader(stream)]
    idx=next(j for j,r in enumerate(rows) if r["id"]==action)
    a,b=rows[idx:idx+2]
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
            frames[i]=(im[25:50,679:710].copy(),crop(im) if crop else cv.resize(im[272:548,576:916],(221,179)) if action!="mantra_s3" else None)
    finally:video.release()
    points=align([a,b],wall,sorted(frames))
    return [(t,i,*frames[i]) for t,i,_ in points]

def counters(windows):
    def digits(d):
        return d.min(axis=2).astype(np.float32)
    # 9,10,11 independently read on A05 and C01, used only for video measurement.
    refs=np.stack([np.median([digits(x[2]) for x in part],axis=0) for part in
                   (windows["A05"][:5],windows["A05"][-5:],windows["C01"][-5:])])
    out={}
    for k,series in windows.items():
        labels=[int(np.abs(refs-digits(d)).mean(axis=(1,2)).argmin())+9 for t,i,d,_ in series]
        if sorted(labels)!=labels or labels[0]!=9:raise ValueError((k,labels))
        out[k]=dict(events={n:transition(series,labels,n) for n in (10,11) if n in labels},
                    last=series[-1][:2],count=labels[-1])
    return out


def track(k):
    # Horizontal position of the visible white mask below the HP bars.
    rows=window(k,"mag_wait")+window(k,"mantra")
    obs=[]
    for j in (84.8,85,85.2,85.35,85.5,85.7,86):
        t,i,_,frame=min(rows,key=lambda x:abs(x[0]-j))
        y,x=np.where(frame[75:87,45:115].min(axis=2)>165)
        obs.append([t,i,float(np.median(x))+45 if len(x)>=10 else None,len(x)])
    return obs


def replay(plan,case,mode="direct-closure"):
    class Trial(f.Base):
        trace_motion=True
        def motion_speed(self,u):
            if case=="normal" and u["name"]==f.battle.INES and not u["active"]:
                return 10
            return super().motion_speed(u)
    b=configure(Trial,"direct-pulse" if case=="center" else mode)(plan,False)
    if case=="continuous":b.cfg["mag_reset"]=False
    result=b.run(103,[],30)
    logs=result["log"]
    kills=[x for x in logs if x["event"]=="kill" and x["id"]<len(f.battle.DATA["spawns"])]
    return dict(kills=kills[9:11],errors=result["errors"],
        controls=[x for x in logs if x["event"] in ("pulse_target","first_bind") and 75<x["t"]<99],
        events=[
        x for x in logs if 93<x["t"]<101 and (x["event"] in ("block","aim","cancel","kill","burst","capture")
        or x["event"]=="hit" and x.get("source")==f.battle.MANTRA
        or x["event"] in ("attack","launch","impact") and x.get("name")==f.battle.INES)])


def main(output):
    groups={k:g for g,p in f.PANELS.items() for k in f.ev.observations(p)}
    keys=("A05","C01","A01","A03","A04","F01","D02","D03","G01")
    obs=counters({k:window(k) for k in keys})
    for k,row in obs.items():
        plan=conditional(f.plan_for(f.PANELS[groups[k]],k),k,"not_before")
        row["mask"]=track(k)
        models=row["models"]={}
        for case in ("base","normal","center","continuous"):
            models[case]=replay(plan,case)
            if models[case]["errors"]:raise ValueError((k,case,models[case]["errors"]))
        print(k,[x["first"][0] for x in row["events"].values()],
              [[round(x["t"],3) for x in v["kills"]] for v in models.values()],flush=True)
    output.write_text(json.dumps(obs,ensure_ascii=False,indent=1),"utf8")


if __name__=="__main__":main(Path(sys.argv[1]))

