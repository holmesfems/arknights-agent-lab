"""Observe two separate regions in ordinary unselected 1x footage."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import window,np,Path,json,f,conditional
from viewer import simulate

def signal(im):
    # White alone also fires on overlapping melee attacks. Isolate the purple S3 hit.
    b,g,r=im[150:231,592:700].astype(np.int16).transpose(2,0,1)
    violet=int(((b>200)&(b-r>30)&(b-g>70)&(r>100)).sum())
    icon=int((im[114:148,631:677].min(axis=2)>210).sum())
    return (violet,*(int((q.min(axis=2)>195).sum()) for q in
                 (im[304:354,867:918],im[382:469,811:927])),icon)

def observe(k):
    high=window(k,"trago_again",signal)
    low=window(k,"drone",signal)
    # Simultaneous bright status icon and local light below, then continued flash.
    top=[(t,i,s) for t,i,d,s in high if 106.7<t<107.3]
    bot=[(t,i,s) for t,i,d,s in low if 112.25<t<113.25]
    upper=next((a[:2] for a,b in zip(top,top[1:]) if a[2][0]>1000 and b[2][0]>1000
                and b[1]==a[1]+1 and a[2][2]<600),None)
    lower=next((a[:2] for a,b in zip(bot,bot[1:]) if a[2][1]>130 and a[2][2]>450
                and b[2][2]>1000 and b[1]==a[1]+1),None)
    return dict(upper=upper,upper_icon=next((x[:2] for x in top if x[2][3]>180),None),lower=lower,top=top,bot=bot)

def trial(p,mode,v):
    r=simulate(p,115,mode)
    if r["errors"]:raise ValueError(r["errors"])
    impacts=[x for x in r["log"] if x["event"]=="impact" and x.get("name")==f.battle.TRAG
             and 105.25<=x["t"]<113]
    bursts=[x for x in r["log"] if x["event"]=="burst" and 104<x["t"]<115]
    fish=[x["id"] for x in r["log"] if x["event"]=="spawn" and x["name"]=="浪裏玄跳"
          and x["pos"]==(5,5) and 100<x["t"]<107]
    upper=next((x for x in impacts if 106.7<x["t"]<107.4),None)
    lower=next((x for x in bursts if x["id"] in fish),None)
    match=bool(upper and upper["pos"][1]<1.5 and abs(upper["pos"][0]-3)<.75)
    return dict(impacts=impacts,bursts=bursts,match=match,
                high_error=30*(upper["t"]-v["upper"][0]) if match and v["upper"] else None,
                low_error=30*(lower["t"]-v["lower"][0]) if lower and v["lower"] else None)

def report(data,mode):
    rows=[v[mode] for v in data.values() if v["upper"]]
    print(mode,sum(x["match"] for x in rows),len(rows),end=" ")
    for key in ("high_error","low_error"):
        a=[v[mode][key] for v in data.values() if v[mode][key] is not None]
        print(len(a),np.percentile(np.abs(a),[50,90]).round(3) if a else None,end=" ")
    print(flush=True)

if __name__=="__main__":
    src=json.loads(Path(sys.argv[1]).read_text("utf8"))
    out=Path(sys.argv[2])
    data=json.loads(out.read_text("utf8")) if out.exists() else {}
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    for k,row in src.items():
        if not row.get("fit") or k.startswith("G3"):continue
        if k not in data:data[k]=observe(k)
        v=data[k]
        print(k,v["upper"],v["lower"],flush=True)
        p=conditional(f.plan_for(paths[k],k),k,"not_before")
        for mode in sys.argv[3:]:
            v[mode]=trial(p,mode,v)
        out.write_text(json.dumps(data,indent=1,ensure_ascii=False),"utf8")
    for mode in sys.argv[3:]:report(data,mode)

