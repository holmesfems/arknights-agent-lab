"""Decode only the opening of held-out films; no images written to disk."""
from sequence import *
from bisect import bisect_left
import csv
import state_detect as hud
from itertools import groupby

def detect(k):
    folder=panel.FILM/f"G3A{k:02}"
    rows=[json.loads(s) for s in (folder/"index.jsonl").read_text("utf-8-sig").splitlines()]
    assert all(row.get("speed") in ("1x",None) for row in rows if row["game_t"]<26)
    with (folder/"battle.frames.csv").open(encoding="utf-8-sig") as stream:
        wall=[float(r["elapsed_sec"]) for r in csv.DictReader(stream)]
    cfg=hud.hud_config(json.loads((panel.ROOT/'knowledge/profiles/mumu-cn.json').read_text("utf8")))
    buttons=hud.load_templates(cfg.get('template_dir')).buttons
    box=cfg["boxes"]["pause_btn"]
    video=cv2.VideoCapture(str(folder/"battle.mp4"))
    timeline=[]
    try:
        for left,right in zip(rows,rows[1:]):
            if right["game_t"]<=12 or left["game_t"]>=26 or right["game_t"]<=left["game_t"]:continue
            start=bisect_left(wall,left["wall_s"])
            end=bisect_left(wall,right["wall_s"])
            video.set(1,start)
            groups=[]
            for i in range(start,end):
                ok,im=video.read()
                if not ok or im.shape[:2]!=(900,1600):raise ValueError((k,i))
                scores=hud.match_button(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),box,buttons,["btn_play","btn_pause"])
                if scores.get("btn_pause",0)<max(cfg["button_min_score"],scores.get("btn_play",0)):continue
                if not groups or i>groups[-1][-1][0]+2:groups.append([])
                small=cv2.resize(im,(960,540))
                # Use the same JPEG round trip as r7/compare.py.
                jpg=cv2.imencode(".jpg",small,[cv2.IMWRITE_JPEG_QUALITY,88])[1]
                b,g,r=cv2.imdecode(jpg,1)[63:137,426:459].astype(int).transpose(2,0,1)
                groups[-1].append((i,int(((b>180)&(r>150)&(b-g>50)).sum())))
            if not groups:continue
            segment=max(groups,key=len)
            for i,count in segment:
                t=round(right.get("gauge_s",left["game_t"])+wall[i]-wall[segment[0][0]],5)
                if 12<=t<26 and (not timeline or t>timeline[-1][0]):timeline.append((t,i,count))
    finally:video.release()
    return cluster(timeline)

def cluster(timeline):
    groups=[]
    for t,i,count in timeline:
        if count<60:continue
        if not groups or t-groups[-1][-1][0]>.2:groups.append([])
        groups[-1].append([t,i,count])
    return [dict(t=g[0][0],frame=g[0][1],length=len(g),peak=max(x[2] for x in g))
            for g in groups if len(g)>=3 and max(x[2] for x in g)>300]

if __name__=="__main__":
    results={}
    for k in (6,9,102,113):
        plan,dp=inputs(k)
        marks=detect(k)
        row=results[k]=dict(plan=plan,marks=marks)
        for mode in ("old","3d","release"):
            row[mode]=compare(plan,dp,marks,mode)
        print(k,len(marks),row["release"]["counts"],row["release"]["errors"],flush=True)
    Path(sys.argv[1]).write_text(json.dumps(results,ensure_ascii=False,indent=1),"utf8")
