import sys
sys.path.insert(0,"g28/motion")
from middle_counter import panel,Path,json,csv,bisect_left,cv,hud,align,np,f,simulate
def frames(k):
    src=panel.FILM/k
    rows=[json.loads(s) for s in (src/"index.jsonl").read_text("utf-8-sig").splitlines()]
    with (src/"battle.frames.csv").open(encoding="utf-8-sig") as stream:
        wall=[float(row["elapsed_sec"]) for row in csv.DictReader(stream)]
    start=next(i for i,r in enumerate(rows) if r["id"]=="horse_again")
    rows=rows[start:start+4]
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
                imgs[i]=im[270:492,700:1370].copy()
    finally:video.release()
    return [(t,i,imgs[i]) for t,i,_ in align(rows,wall,sorted(imgs))]
def bars(im):
    b,g,r=cv.split(im[168:198,260:420])
    mask=((r>155)&(g>55)&(g<145)&(b<94)&(r.astype(int)-g>70))
    runs=[]
    for y,row in enumerate(mask):
        xs=np.where(np.diff(np.r_[False,row,False]))[0]
        for l,h in xs.reshape(-1,2):
            if 32<h-l<60:runs.append((y+168,int(l)+260,int(h-l)))
    return runs

def widths(im):
    runs=bars(im)
    out=[]
    for lo,hi in [(315,342),(285,315)]:
        values=[w for y,x,w in runs if lo<=x<hi]
        if len(values)<2:return None
        out.append(float(np.median(values)))
    return out

def drops(rows):
    # Joint changes in two HP bars. Require evidence over two consecutive samples.
    base=np.median([w for t,i,w in rows[:3] if w],axis=0)
    result=[]
    for j in range(3,len(rows)-1):
        t,i,w=rows[j]
        nxt=rows[j+1]
        if w is None or nxt[2] is None or nxt[1]!=i+1:continue
        if np.all(base-np.maximum(w,nxt[2])>=2):
            result.append(dict(t=t,frame=i,before=base.tolist(),after=w))
            base=np.mean([w,nxt[2]],axis=0)
    return result

def audit(g,k):
    video=frames(k)
    # Select high-contrast horizontal line effect at the far right of the board.
    flashes=[(t,i) for t,i,im in video if (im[120:200,510:].min(axis=2)>205).sum()>500]
    t0=flashes[0][0]
    rows=[(t,i,widths(im)) for t,i,im in video if -.32<t-t0<.22]
    hits=drops(rows)
    data=dict(line=flashes,bars=rows,drops=hits,models={})
    for mode in ("direct-capture","direct-contact","direct-edge"):
        r=simulate(f.plan_for(f.PANELS[g],k),112,mode)
        if r["errors"]:raise ValueError(r["errors"])
        stones=[e for e in r["log"] if e["event"]=="stone" and e["t"]>=video[0][0]]
        counts={}
        for e in r["log"]:
            if e["event"]=="slow" and e["t"]>=video[0][0]:
                counts.setdefault(e["id"],[]).append(e["t"])
        paired=sum(len(ts)==2 and ts[-1]-ts[0]<=.2 for ts in counts.values())
        data["models"][mode]=dict(stones=stones,targets=counts,paired=paired,
            interval_F=round(30*(stones[1]["t"]-stones[0]["t"]),2) if len(stones)==2 else None)
    return data

if __name__=="__main__":
    data={}
    for g,k in zip(("development","validation","holdout"),("D02","D03","G01")):
        d=data[k]=audit(g,k)
        print(k,d["drops"],[(m,v["interval_F"],v["paired"]) for m,v in d["models"].items()])
    Path(sys.argv[1]).write_text(json.dumps(data,ensure_ascii=False,indent=1),"utf8")

