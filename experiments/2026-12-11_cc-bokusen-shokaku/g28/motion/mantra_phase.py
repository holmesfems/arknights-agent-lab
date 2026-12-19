import sys
sys.path.insert(0,"g28/motion")
from middle_counter import panel,Path,json,csv,bisect_left,cv,hud,align,np,f,simulate
def frames(k):
    src=panel.FILM/k
    rows=[json.loads(s) for s in (src/"index.jsonl").read_text("utf-8-sig").splitlines()]
    with (src/"battle.frames.csv").open(encoding="utf-8-sig") as stream:
        wall=[float(row["elapsed_sec"]) for row in csv.DictReader(stream)]
    start=next(i for i,r in enumerate(rows) if r["id"]=="mantra_s3")
    rows=rows[start:next(i for i,r in enumerate(rows) if r["game_t"]>113)+1]
    cfg=hud.hud_config(json.loads((panel.ROOT/'knowledge/profiles/mumu-cn.json').read_text("utf8")))
    buttons=hud.load_templates(cfg.get('template_dir')).buttons
    video=cv.VideoCapture(str(src/'battle.mp4'))
    imgs={}
    first=bisect_left(wall,rows[0]['wall_s'])
    try:
        video.set(1,first)
        for i in range(first,bisect_left(wall,rows[-1]['wall_s'])):
            ok,im=video.read()
            assert ok and im.shape[:2]==(900,1600)
            scores=hud.match_button(cv.cvtColor(im,cv.COLOR_BGR2GRAY),cfg["boxes"]["pause_btn"],buttons,["btn_play","btn_pause"])
            if scores.get("btn_pause",0)>=max(cfg["button_min_score"],scores.get("btn_play",0)):
                imgs[i]=cv.resize(im[170:280,440:555],(69,66))
    finally:video.release()
    return [(t,i,imgs[i]) for t,i,_ in align(rows,wall,sorted(imgs))]


def score(pic):
    b,g,r=cv.split(pic[17:49,14:44])
    return [int(((b>225)&(g>200)&(r>125)).sum()),int(((b>220)&(g>200)&(r>190)).sum()),int(((b>210)&(g>175)&(b>r.astype(int)+45)).sum())]
def collect(k):
    if k.startswith("G3"):
        folder=panel.OUT/k
        return [[t,i,*score(cv.imread(str(folder/f"{i}.jpg"))[102:168,264:333])] for t,i,_ in __import__("motion_clock").recording(panel,k) if 95.8<=t<113.55]
    return [[t,i,*score(pic)] for t,i,pic in frames(k)]

from modes import configure
from statistics import median
from sequence import summary

# Calibration takes only. None of the playback timestamps are engine inputs.
TRAIN=("D02","G3A05")
NOT_TRAIN=("D03","G3A03","G3A04","G01")
ADDITIONAL=("A05","C01","F01")

def plan(k):
    if k.startswith("G3"):return f.build(int(k[-1]))
    return f.plan_for(f.PANELS[dict(D02="development",D03="validation",A05="validation",G01="holdout",C01="holdout",F01="holdout")[k]],k)

def pulses(data):
    groups=[]
    for t,i,n,white,blue in data:
        if n<120 or blue<100:continue
        if not groups or t-groups[-1][-1][0]>.23:groups.append([])
        groups[-1].append((t,i,n))
    return [g[0][:2] for g in groups if max(v[2] for v in g)>300]

def slots(times,cast,period):
    # Assign each flash to a cycle without substituting the following shot
    # when a pause or a selection overlay hides one of the markers.
    out={}
    for t in times:
        index=int((t-cast)/period)
        if index in out:raise ValueError(("ambiguous",t,cast,index))
        out[index]=t
    return out

def trial(k,marks,mode):
    b=configure(type("Phase",(f.Base,),{"trace_motion":True}),mode)(plan(k),False)
    n=f.battle.MANTRA
    period=b.spec[n][1]["interval"]
    cast=next(e["t"] for e in b.plan["events"] if e.get("name")==n and e["op"]=="skill")
    stop=113.55
    r=b.run(stop,[],30)
    if r["errors"]:
        return dict(infeasible=r["errors"][0],error=[],detected=marks,missing=None,extra=None,
                    sp=[e for e in r["log"] if e["event"]=="sp_shortfall"])
    releases=sorted({e["t"] for e in r["log"] if e["event"]=="launch" and e.get("name")==n and e["t"]>=cast})
    pred=slots(releases,cast,period)
    obs=slots([t for t,i in marks if cast<=t<stop],cast,period)
    err=[round((pred[j]-obs[j])*30,3) for j in sorted(obs.keys() & pred.keys())]
    phase=[round((t-cast-j*period)*30,3) for j,t in obs.items()]
    return dict(cast=cast,period=period,detected=obs,predicted=pred,phase=phase,
                error=err,stats=summary(err),missing=sorted(obs.keys()-pred.keys()),
                extra=sorted(pred.keys()-obs.keys()))

def fit(samples):
    groups=[trial(k,samples[k],"direct-contact") for k in TRAIN]
    return dict(source="video flash phase estimate, see MANTRA.md",hz=30,
                frames=round(median(median(x["phase"]) for x in groups)))

def main(folder,fit_only):
    folder.mkdir(parents=True,exist_ok=True)
    data={}
    for k in TRAIN if fit_only else TRAIN+NOT_TRAIN+ADDITIONAL:
        path=folder/("m-"+k+".json")
        if not path.exists():path.write_text(json.dumps(collect(k)),"utf8")
        data[k]=pulses(json.loads(path.read_text("utf8")))
    value=fit(data)
    (folder/"mantra_phase.json").write_text(json.dumps(value,indent=1),"utf8")
    print(value)
    if fit_only:return
    if json.loads(Path("g28/motion/mantra_phase.json").read_text("utf8"))!=value:
        raise ValueError("Re-estimated phase differs from the installed model")
    report={}
    # Independent optical check. Even for invalid inputs the elapsed time from
    # the recorded skill to the flash is measurable. No simulated events here.
    optical={}
    for k in ADDITIONAL:
        cast=next(e["t"] for e in plan(k)["events"] if e.get("name")==f.battle.MANTRA and e["op"]=="skill")
        b=f.Base(plan(k),False)
        period=b.spec[f.battle.MANTRA][1]["interval"]
        obs=slots([t for t,i in data[k] if cast<=t<113.55],cast,period)
        optical[k]=[round((t-cast-j*period)*30,3) for j,t in obs.items()]
    for phase in [30*b.cfg["ally_windup"],value["frames"]]:
        print("conditional",phase,summary([phase-x for row in optical.values() for x in row]))
    (folder/"mantra-optical.json").write_text(json.dumps(optical,indent=1),"utf8")
    for mode in ("direct-contact","direct-mantra","direct-mantra-start"):
        rows=report[mode]={k:trial(k,marks,mode) for k,marks in data.items()}
        for keys in (TRAIN,NOT_TRAIN,ADDITIONAL):
            print(mode,keys,summary([e for k in keys for e in rows[k]["error"]]),
                  [(k,len(rows[k]["detected"]),rows[k]["missing"],rows[k]["extra"]) for k in keys])
    (folder/"mantra-audit.json").write_text(json.dumps(report,indent=1),"utf8")
if __name__=="__main__":main(Path(sys.argv[1]),"--fit" in sys.argv)

