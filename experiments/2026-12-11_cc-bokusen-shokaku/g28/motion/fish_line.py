"""Match the second Wang pair to horizontal light and a moving HP bar."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import window,cv,np,Path,json,f,conditional,configure
from stone_speed import H

def sample(im):
    b,g,r=im[492:510,760:1050].astype(np.int16).transpose(2,0,1)
    mask=((r>140)&(r-g>60)&(g-b>5)&(g<163)&(g>50)&(b<110)).astype('uint8')
    bars=[(int(x+760),int(y+492),int(w)) for x,y,w,h,n in cv.connectedComponentsWithStats(mask)[2][1:]
          if 72<=w<=94 and 3<=h<=9]
    return int((im[390:470,1210:1370].min(axis=2)>205).sum()),bars

def fit(points):
    if len(points)<25 or points[-1][0]-points[0][0]<1.5:return None
    t,i,x,y,w=np.asarray(points).T
    # Only the slope is compared. Origin depends on unknown bar anchor.
    xs=cv.perspectiveTransform(np.float32([np.column_stack([x+42,y-41])])*.6,H)[0,:,0]
    speed,offset=np.polyfit(t,xs,1)
    return dict(speed=round(float(-speed),4),residual=round(float(np.std(xs-speed*t)),4))

def collect(k):
    from counter_wave import panel
    rows=[json.loads(s) for s in (panel.FILM/k/"index.jsonl").read_text("utf-8-sig").splitlines()]
    parts=[a["id"] for a,b in zip(rows,rows[1:]) if a["game_t"]<112 and
           b["game_t"]>108 and b["game_t"]-a["game_t"]>.4]
    if not any(a["id"]=="horse_again" and a["game_t"]<=108 for a in rows):
        return dict(flash=None,points=[],fit=None,skip="no stone placement")
    if not parts:return dict(flash=None,points=[],fit=None,skip="incomplete footage")
    frames=[r for action in parts for r in window(k,action,sample) if r[0]>=108]
    bright=[(t,i) for t,i,_,(v,bars) in frames if v>500]
    flash=next((a for a,b in zip(bright,bright[1:]) if b[1]==a[1]+1),None)
    if not flash:return dict(flash=None,points=[],fit=None)
    points=[(t,i,*bars[0]) for t,i,_,(v,bars) in frames if len(bars)==1 and flash[0]<=t<flash[0]+2.5]
    return dict(flash=flash,points=points,fit=fit(points))

def predict(p,mode):
    cls=configure(type("Trial",(f.Base,),dict(trace_motion=True)),mode)
    b=cls(p,False)
    l=b.run(113,[],30)
    events=l["log"]
    pair=[e for e in events if e["event"]=="stone" and 107<e["t"]<113]
    targets={}
    for x in events:
        if x["event"]=="slow" and 107<x["t"]<113:
            targets.setdefault(x["id"],[]).append(x["t"])
    fish=[x["id"] for x in events if x["event"]=="spawn" and x["name"]=="浪裏玄跳"
          and x["pos"]==(5,5) and 100<x["t"]<107]
    hits=targets.get(fish[0],[]) if len(fish)==1 else []
    return dict(errors=l["errors"],pair=pair,hits=hits,
        horizontal=len(pair)==2 and pair[0]["pos"][1]==pair[1]["pos"][1],
        double=len(hits)==2 and 0<=hits[1]-hits[0]<=.2,
        dives=[x for x in b.stage.events if x["op"]=="dive" and x["id"] in fish])

if __name__=="__main__":
    out=Path(sys.argv[1])
    names=list(json.loads(Path("g28/motion/ines_modes.json").read_text("utf8"))["labels"])
    names.extend("G3A0"+str(i) for i in (3,4,5,6))
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    data=json.loads(out.read_text("utf8")) if out.exists() else {}
    for k in names:
        if k not in data:data[k]=collect(k)
        row=data[k]
        if "skip" in row:continue
        p=f.build(int(k[-1])) if k.startswith("G3") else conditional(f.plan_for(paths[k],k),k,"not_before")
        for mode in sys.argv[2:]:row[mode]=predict(p,mode)
        print(k,row["flash"],row["fit"],[row[m]["double"] for m in sys.argv[2:]],flush=True)
        out.write_text(json.dumps(data,indent=1,ensure_ascii=False),"utf8")

