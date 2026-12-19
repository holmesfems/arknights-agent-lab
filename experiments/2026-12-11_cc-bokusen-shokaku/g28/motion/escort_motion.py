"""Independent HP ring and purple flash locations near the paired cages."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import window,cv,np,Path,json,f,conditional
from stone_speed import H
from viewer import simulate
from cage_window import predict, assess


def crop(im):
    return im[380:547,815:1060].copy()


def signals(im,ref):
    _,score,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(im[94:],ref,cv.TM_CCOEFF_NORMED))
    b,g,r=im[:105].astype(np.int16).transpose(2,0,1)
    yy,xx=np.where((b>195)&(b-r>30)&(b-g>65)&(r>95))
    return [x+827,y+486,round(score,4),len(xx),int(np.median(xx)+815) if len(xx) else None]


def flash(points):
    for a,b in zip(points,points[1:]):
        if a[0]>=113.25 and b[1]==a[1]+1 and min(a[5],b[5])>2000:
            return [a[0],a[1],(a[6]+b[6])/2]
    return None


def observe(keys):
    base=window("D02","drone",crop)
    ref=next(im for t,i,d,im in base if i==5870)[129:153,178:202]
    out={}
    for k in keys:
        frames=base if k=="D02" else window(k,"drone",crop)
        pts=[[t,i,*signals(im,ref)] for t,i,d,im in frames if t>=110.2]
        # Follow the status ring below the overlapping enemy bars.
        seq=[p for p in pts if 110.3<=p[0]<111.3 and p[4]>.6 and 490<p[3]<530]
        if len(seq)<12 or seq[-1][0]-seq[0][0]<.6:
            raise ValueError((k,len(seq)))
        t,i,x,y,*_=np.array(seq,dtype=float).T
        xy=cv.perspectiveTransform(np.float32([np.column_stack([x,y-19])])*.6,H)[0]
        slope,intercept=np.polyfit(t,xy,1)
        rms=float(np.sqrt(np.mean((xy-t[:,None]*slope-intercept)**2)))
        out[k]=dict(flash=flash(pts),velocity=slope.tolist(),rms=rms,points=pts)
    return out


def project(pos):
    return float(cv.perspectiveTransform(np.float32([[pos[:2]]]),np.linalg.inv(H))[0,0,0]/.6)


def compare(p,mode,obs,cage):
    r=simulate(p,120,mode)
    log=r["log"]
    names={x["id"]:x["name"] for x in log if x["event"]=="spawn"}
    hits=[x for x in log if x["event"]=="impact" and x.get("name")==f.battle.TRAG and 113<=x["t"]<114]
    edge=predict(log,cage["start"][0],cage["end"][0])
    row=dict(cage_errors=assess(cage,edge),input_errors=r["errors"],hits=hits)
    if len(hits)==1 and obs["flash"]:
        x=hits[0]
        row.update(enemy=names[x["target"]],error_px=project(x["pos"])-obs["flash"][2],
                   error_f=30*(x["t"]-obs["flash"][0]))
    return row


if __name__=="__main__":
    src=Path(sys.argv[1])
    cages=json.loads(Path(__file__).with_name("cage_v2.json").read_text("utf8"))
    if src.exists():
        marks=json.loads(src.read_text("utf8"))
    else:
        marks=observe(cages)
        src.write_text(json.dumps(marks),"utf8")
    for k,v in marks.items():
        print(k,v["flash"],np.round(v["velocity"],3),round(v["rms"],4))
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    data={}
    for mode in sys.argv[3:]:
        data[mode]=rows={k:compare(conditional(f.plan_for(paths[k],k),k,"not_before"),
                                  mode,v,cages[k]) for k,v in marks.items()}
        pairs=[v for v in rows.values() if "error_px" in v]
        print(mode,len(pairs),[v["enemy"] for v in pairs])
        for values in [[v["error_px"] for v in pairs],[v["error_f"] for v in pairs]]+[
                [v["cage_errors"][j] for v in rows.values() if len(v["cage_errors"])>j] for j in range(3)]:
            print(len(values),np.percentile(np.abs(values),[50,90]).round(3) if values else "-")
    Path(sys.argv[2]).write_text(json.dumps(data,ensure_ascii=False,indent=1),"utf8")
