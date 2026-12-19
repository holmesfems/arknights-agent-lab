"""Post-S2 normal projectiles. Recorded images never enter combat decisions."""
from cancel_window import FILMS,trial,f,conditional,Path,sys,simulate,read,dump,window,cv,np,distribution,ps
from archive_target import counted
from joint_error import compare
EXTRA=("A01","A03")
MODES=("local-bounce","local-bounce-knives","local-bounce-begin","local-bounce-transition",
       "nerve-bounce","nerve-bounce-transition")

def gray(im):return cv.cvtColor(im,cv.COLOR_BGR2GRAY)

def detect(rows,ref):
    events=[]
    for t,i,_,im in rows:
        if t<91:continue
        s=float(cv.matchTemplate(gray(im)[39:81,151:187],ref,cv.TM_CCOEFF_NORMED).max())
        if s>=.60:events.append(dict(t=t,frame=i,score=round(s,4)))
    return events

def observe(folder):
    series={k:window(k,"mountain",lambda im:im[90:330,530:790].copy()) for k in FILMS+EXTRA}
    ref=gray(next(im for _,i,_,im in series["A04"] if i==4997))[43:76,158:180]
    out={}
    pictures=[]
    for k,rows in series.items():
        times={i:t for t,i,_,_ in rows}
        ims={i:im for _,i,_,im in rows}
        shots=out[k]=detect(rows,ref)
        if len(shots)!=3:raise ValueError((k,shots))
        # Manually reviewed first two contacts. Third is obscured by another effect.
        for event,delay in zip(shots,(5 if k=="A05" else 4,4)):
            frame=event["frame"]+delay
            event.update(contact_frame=frame,contact=times[frame])
        pictures.append(np.hstack([ims[s["frame"]+j][35:205,85:192] for s in shots[:2] for j in range(7)]))
    if not cv.imwrite(str(folder/"knives.jpg"),np.vstack(pictures)):raise ValueError(folder)
    return out

def extract(log,shots):
    unit=f.battle.INES
    end=next(x["t"] for x in log if x["event"]=="end" and x.get("name")==unit and 89<x["t"]<92)
    launches=[x for x in log if x["event"]=="launch" and x["name"]==unit and x["t"]>=end]
    out=[]
    for i,(s,x) in enumerate(zip(shots,launches)):
        stop=launches[i+1]["t"] if i+1<len(launches) else float("inf")
        impact=next((e for e in log if x["t"]<=e["t"]<stop and e["event"] in ("impact","miss")
                     and e.get("name")==unit and e.get("target")==x["target"]),None)
        row=dict(launch=x,impact=impact,error=round(30*(x["t"]-s["t"]),3))
        if "contact" in s and impact and impact["event"]=="impact":
            row.update(contact_error=round(30*(impact["t"]-s["contact"]),3))
        out.append(row)
    return dict(end=end,shots=out,window_count=sum(91<=x["t"]<93.59 for x in launches),
        timeline=[x for x in log if 90<=x["t"]<=97 and (
            x.get("name")==unit and x["event"] in ("ranking","attack","launch","first_bind","interrupted","block")
            or x["event"]=="aim" and x.get("target")==unit)])

def audit(folder):
    obs=read(folder/"knives.json")
    marks=read(folder/"cancel_obs.json")
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    results={}
    for mode in MODES:
        cases=results[mode]={}
        for k in FILMS+EXTRA:
            plan=conditional(f.plan_for(paths[k],k),k,"not_before")
            r=simulate(plan,105.25,"direct-"+mode)
            if r["errors"]:
                cases[k]=dict(errors=r["errors"])
                continue
            row=cases[k]=extract(r["log"],obs[k])
            if k in marks and len(counted(r["log"]))>=12:row.update(later=trial(r["log"],marks[k]))
        for group in (FILMS,EXTRA):
            a=[cases[k] for k in group if "errors" not in cases[k]]
            errors=[[s[name] for x in a for s in x["shots"] if name in s] for name in ("error","contact_error")]
            print(mode,len(a),sum(x["window_count"] for x in a),[(len(z),distribution(z)["median"],distribution(z)["p90"]) if z else None for z in errors],
                  sum(x.get("later",{}).get("matches",0) for x in a),flush=True)
    return results

def score(folder):
    ps.MODES=("tile",)+MODES
    out=ps.evaluate(folder)
    for m in MODES:
        if not m.endswith("-transition"):continue
        pair=compare([folder/(a+"-prefix.json") for a in (m.removesuffix("-transition"),m)])
        out[m]=pair
        for g in sorted(set(x["group"] for x in pair)):
            print(m,g,[tuple(map(sum,zip(*(x["errors"][1:] for x in pair if x["metric"]==metric and x["group"]==g)))) for metric in ("kills","dp","slots")])
    return out
if __name__=="__main__":
    folder=Path(sys.argv[2])
    task,name={"observe":(observe,"knives"),"audit":(audit,"knives_audit"),"score":(score,"knives_score")}[sys.argv[1]]
    dump(folder/(name+".json"),task(folder))
