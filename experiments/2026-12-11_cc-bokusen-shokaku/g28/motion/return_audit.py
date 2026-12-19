import sys
sys.path.insert(0,"g28/motion")
from middle_counter import panel,Path,json,csv,bisect_left,cv,hud,align,np,f,simulate
def frames(k):
    src=panel.FILM/k
    rows=[json.loads(s) for s in (src/"index.jsonl").read_text("utf-8-sig").splitlines()]
    with (src/"battle.frames.csv").open(encoding="utf-8-sig") as stream:
        wall=[float(row["elapsed_sec"]) for row in csv.DictReader(stream)]
    start=next(i for i,r in enumerate(rows) if r["id"]=="horse_start")
    rows=rows[start:next(i for i,r in enumerate(rows) if r["id"]=="horse_again")+1]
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
                imgs[i]=cv.resize(im,(960,540))[120:433,552:863].copy()
    finally:video.release()
    return [(t,i,imgs[i]) for t,i,_ in align(rows,wall,sorted(imgs))]

from stone_speed import H
from modes import configure
from math import dist
from statistics import median
def bars(im):
    b,g,r=cv.split(im)
    mask=((r>155)&(g>55)&(g<145)&(b<94)&(r.astype(int)-g>70)).astype("uint8")
    rows=[]
    for x,y,w,h,n in cv.connectedComponentsWithStats(mask)[2][1:]:
        if 18<=w<=40 and 2<=h<=6:
            u,v=int(x+552),int(y+120)
            p=cv.perspectiveTransform(np.float32([[[u+26,v-22]]]),H)[0,0]
            rows.append([u,v,int(w),*[round(float(z),3) for z in p]])
    return sorted(rows)
def measure(k):
    return [[t,i,bars(im)] for t,i,im in frames(k)]

def paired(rows):
    # Ordinary view, three bars in the lane. Keep measurements independent of model.
    points=[]
    for t,i,raw in rows:
        if not 80<=t<=105 or i%3:continue
        bars=sorted((v for v in raw if 585<v[0]<652),key=lambda v:v[1])
        if len(bars)==3 and all(6.7<x[3]<7.3 for x in bars):
            points.append((t,i,[x[3:] for x in bars]))
    return points

def run(plan,points,mode):
    class Trial(f.Base):trace_motion=True
    b=configure(Trial,mode)(plan,False)
    r=b.run(126,[x[0] for x in points],30)
    by_time={x["t"]:x for x in r["frames"]}
    obs=[]
    for t,i,real in points:
        if t not in by_time:continue
        sim=sorted([a["pos"] for a in by_time[t]["enemies"].values()
                    if a["name"]=="挟潮・来"],key=lambda p:p[1])
        if len(sim)!=3:continue
        obs.append([t,i,real,sim,[round(dist(x,y),4) for x,y in zip(real,sim)]])
    stats={}
    for name,start,end in (("early",80,85),("before",95,100),("after",101,105)):
        sample=[x for x in obs if start<=x[0]<end]
        stats[name]=dict(n=len(sample),error=[round(median(x[4][i] for x in sample),3) for i in range(3)],
                         separation=round(median(x[2][2][1]-x[2][0][1] for x in sample),3),
                         predicted=round(median(x[3][2][1]-x[3][0][1] for x in sample),3))
    events=[e for e in r["log"] if e["t"]>=107 and e["event"] in ("stone","slow","writer","burst","capture","kill")]
    return dict(stats=stats,positions=obs,events=events,errors=r["errors"][:1],
                writes=[e for e in r["stage_events"] if e["op"]=="write"])

def audit(folder):
    result={}
    for g,k in zip(("development","validation","holdout"),("D02","D03","G01")):
        cache=folder/(k+"bar.json")
        if not cache.exists():
            cache.write_text(json.dumps(measure(k)),"utf8")
        obs=paired(json.loads(cache.read_text("utf8")))
        row=result[k]={}
        for m in ("direct-contact","direct-edge","direct-rejoin","direct-rejoin-edge"):
            d=row[m]=run(f.plan_for(f.PANELS[g],k),obs,m)
            print(k,m,[x["error"] for x in d["stats"].values()],[x["t"] for x in d["events"] if x["event"]=="stone"][:2])
    return result

if __name__=="__main__":
    folder=Path(sys.argv[1])
    folder.mkdir(exist_ok=True,parents=True)
    (folder/"return-audit.json").write_text(json.dumps(audit(folder),ensure_ascii=False),"utf8")

