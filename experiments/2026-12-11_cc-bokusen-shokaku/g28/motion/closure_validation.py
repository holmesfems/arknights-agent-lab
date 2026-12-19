"""Out-of-fit optical check of Closure normal attacks. Keep frame scores only."""
import sys
sys.path.insert(0,"g28/motion")
from middle_counter import panel,Path,json,csv,bisect_left,cv,hud,align,np,f,simulate
from closure_clock import match,detect

MODES=("direct-mantra","direct-closure")


def scan(k):
    src=panel.FILM/k
    rows=[json.loads(s) for s in (src/"index.jsonl").read_text("utf-8-sig").splitlines()]
    rows=rows[max(0,sum(r["game_t"]<29 for r in rows)-1):sum(r["game_t"]<69 for r in rows)+1]
    with (src/"battle.frames.csv").open(encoding="utf-8-sig") as stream:
        wall=[float(row["elapsed_sec"]) for row in csv.DictReader(stream)]
    cfg=hud.hud_config(json.loads((panel.ROOT/'knowledge/profiles/mumu-cn.json').read_text("utf8")))
    buttons=hud.load_templates(cfg.get('template_dir')).buttons
    video=cv.VideoCapture(str(src/'battle.mp4'))
    counts={}
    first=bisect_left(wall,rows[0]['wall_s'])
    try:
        video.set(1,first)
        for i in range(first,bisect_left(wall,rows[-1]['wall_s'])):
            ok,im=video.read()
            if not ok or im.shape[:2]!=(900,1600):raise ValueError((k,i))
            scores=hud.match_button(cv.cvtColor(im,cv.COLOR_BGR2GRAY),cfg["boxes"]["pause_btn"],buttons,["btn_play","btn_pause"])
            if scores.get("btn_pause",0)>=max(cfg["button_min_score"],scores.get("btn_play",0)):
                patch=cv.resize(im[350:385,440:475],(21,21))
                counts[i]=int(np.count_nonzero(patch[2:,:20,2]>210))
    finally:video.release()
    return [(t,i,counts[i]) for t,i,_ in align(rows,wall,sorted(counts)) if 30<t<68]


def validate(folder,k):
    path=folder/f"markers-{k}.json"
    if not path.exists():path.write_text(json.dumps(scan(k)),"utf8")
    obs=[dict(t=t,image=i) for t,i in detect(json.loads(path.read_text("utf8"))) if t>=31]
    plan=f.plan_for(f.PANELS["holdout"],k)
    result=dict(observations=obs)
    for mode in MODES:
        r=simulate(plan,68,mode)
        if r["errors"]:raise ValueError((k,r["errors"][0]))
        releases=[x for x in r["log"] if x["event"]=="launch" and x["name"]==f.battle.CLOSURE and 31<=x["t"]<68]
        result[mode]=dict(launches=len(releases),paired=match(obs,releases,mode))
    return result


def summarize(rows):
    for k,row in rows.items():
        common=[x for x in row["observations"] if all(m in x for m in MODES)]
        print(k,len(row["observations"]),len(common),[(row[m]["launches"],row[m]["paired"],
              np.percentile([abs(x[m]["error_F"]) for x in common],[50,90]).round(2).tolist()) for m in MODES])


if __name__=="__main__":
    folder=Path(sys.argv[1])
    folder.mkdir(parents=True,exist_ok=True)
    report={}
    for key in ("B01","G01","C01","F01"):
        report[key]=validate(folder,key)
        (folder/"closure_validation.json").write_text(json.dumps(report,indent=1),"utf8")
        summarize({key:report[key]})

