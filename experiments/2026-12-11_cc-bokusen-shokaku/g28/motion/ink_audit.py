import sys
sys.path.insert(0,"g28/motion")
from middle_counter import panel,Path,json,csv,bisect_left,cv,hud,align,np,f,simulate
def frames(k):
    src=panel.FILM/k
    rows=[json.loads(s) for s in (src/"index.jsonl").read_text("utf-8-sig").splitlines()]
    with (src/"battle.frames.csv").open(encoding="utf-8-sig") as stream:
        wall=[float(row["elapsed_sec"]) for row in csv.DictReader(stream)]
    start=next(i for i,r in enumerate(rows) if r["id"]=="stone6")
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
                imgs[i]=im[266:700,1200:1430].copy()
    finally:video.release()
    return [(t,i,imgs[i]) for t,i,_ in align(rows,wall,sorted(imgs))]

from stone_speed import H
from modes import configure
from math import dist
from statistics import median


from return_audit import run,paired,measure

def measure_marks(samples):
    # Screen-space landmarks for the three exposed parts of the Camp character.
    marks=[]
    for sec,x,y,w,h,threshold in [(44,76,165,46,20,200),(53,98,285,39,7,10),(70,150,388,24,7,80)]:
        rows=[]
        for t,i,p in samples:
            if sec-1.5<t<sec+.5:
                count=int((p[y:y+h,x:x+w].min(axis=2)>75).sum())
                rows.append([t,i,count])
        first=next((j for j in range(1,len(rows)-2)
                    if rows[j-1][2]<threshold and rows[j+2][1]==rows[j][1]+2
                    and min(r[2] for r in rows[j:j+3])>=threshold),None)
        if first is None:raise ValueError(("No mark",sec))
        marks.append(dict(first=rows[first][:2],previous=rows[first-1][:2],scores=rows))
    return marks

def compare(g,k,marks,points):
    models={}
    for mode in ("direct-rejoin","direct-rejoin-edge","direct-ink","direct-ink-edge"):
        d=run(f.plan_for(f.PANELS[g],k),points,mode)
        writes=[e for e in d["writes"] if e.get("glyph")=="Camp"]
        times={tuple(e["pos"]):e["t"] for e in writes}
        d["timing_F"]=[round(30*(times[p]-row["first"][0]),2) if p in times else None
                        for p,row in zip(((9,3),(9,4),(9,5)),marks)]
        models[mode]=d
        print(k,mode,d["timing_F"],d["stats"]["after"]["error"],flush=True)
    return dict(marks=marks,models=models)

if __name__=="__main__":
    folder=Path(sys.argv[1])
    folder.mkdir(exist_ok=True,parents=True)
    result={}
    for g,k in zip(("development","validation","holdout"),("D02","D03","G01")):
        cache=folder/(k+"bar.json")
        if not cache.exists():cache.write_text(json.dumps(measure(k)),"utf8")
        data=paired(json.loads(cache.read_text("utf8")))
        result[k]=compare(g,k,measure_marks(frames(k)),data)
    (folder/"ink-audit.json").write_text(json.dumps(result,ensure_ascii=False),"utf8")

