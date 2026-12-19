"""Trajectory changes during one continuous 1x interval. Film annotations only."""
from ines_transition import FILMS,EXTRA,f,window,cv,np,conditional,simulate,Path,sys,trial,dump,read,distribution,ps,compare
from archive_target import counted
# Manually inspected first visible dagger after resuming play. For A05
# the second dagger is already moving on the first clear image.
FIRST=dict(D02=3757,D03=3738,A05=3726,G01=3709,F01=3711,A04=3719,C01=3773,A01=3723,A03=3721)
MODES=("local-bounce","local-bounce-aura","local-bounce-transition","local-bounce-transition-aura",
       "nerve-bounce-transition")

def trace_x(m):
    b,g,r=m[104:138,120:180].astype(int).transpose(2,0,1)
    _,x=np.where((b>175)&(r>120)&(b>g+28)&(r>g+12))
    if len(x)<50:raise ValueError("insufficient trail")
    return float(np.median(x))+120

def switch(xs):
    first,second,third=xs[:3]
    if third<=first:raise ValueError("no clear rightward shift")
    return 2 if abs(second-third)<abs(second-first) else 3

def observe(folder):
    out={}
    pictures=[]
    for k in FILMS+EXTRA:
        data=window(k,"closure_again",lambda im:im[90:330,530:790].copy())
        images={i:m for t,i,_,m in data}
        times={i:t for t,i,_,m in data}
        series=[]
        for j in range(5):
            i=FIRST[k]+28*j
            series.append(dict(frame=i,t=times[i],x=trace_x(images[i+5]),uncertain=k=="A05" and j==1))
        pictures.append(np.hstack([images[x["frame"]+j][31:223,78:190] for x in series for j in (0,5)]))
        xs=[e["x"] for e in series]
        out[k]=dict(launches=series,switch=switch(xs))
        print(k,xs,out[k]["switch"])
    if not cv.imwrite(str(folder/"switch.jpg"),np.vstack(pictures)):raise ValueError(folder)
    return out

def sequence(log,obs):
    shots=[x for x in log if x["event"]=="launch" and x.get("name")==f.battle.INES and 70.85<=x["t"]<75.85]
    ids=[x["target"] for x in shots]
    change=next((i+1 for i,x in enumerate(ids) if x!=ids[0]),None)
    toward=bool(change and shots[change-1]["destination"][0]>shots[0]["destination"][0])
    aimed=[x for x in log if x["event"]=="ranking" and x["name"]==f.battle.INES and 70.25<x["t"]<75.5]
    binds=[x for x in log if x["event"]=="first_bind" and x["t"]>=60]
    return dict(launches=shots,change=change,right=toward,rank=aimed,bindings=binds,
                match=toward and change==obs["switch"],
                error=[round(30*(x["t"]-y["t"]),3) for x,y in zip(shots,obs["launches"]) if not y["uncertain"]])

def audit(folder):
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    obs=read(folder/"switch.json")
    marks=read(folder/"cancel_obs.json")
    out={}
    for m in MODES:
        a=out[m]={}
        for k in FILMS+EXTRA:
            p=conditional(f.plan_for(paths[k],k),k,"not_before")
            r=simulate(p,105.25,"direct-"+m)
            row=a[k]=dict(errors=r["errors"])
            if r["errors"] and r["errors"][0]["t"]<75.85:continue
            l=r["log"]
            row.update(sequence(l,obs[k]))
            if not r["errors"] and k in marks and len(counted(l))>=12:row["later"]=trial(l,marks[k])
        values=[v["later"] for v in a.values() if "later" in v]
        print(m,[(k,v.get("change"),len(v.get("launches",[])))for k,v in a.items()],
              sum(v.get("match",False) for v in a.values()),
              distribution([e for v in a.values()for e in v.get("error",[])]),len(values),
              sum(v["matches"] for v in values),
              [round(distribution([v["errors"][j] for v in values])["mean"],2) for j in range(3)] if values else [],flush=True)
    return out

def score(folder):
    ps.MODES=("tile",)+MODES
    out=ps.evaluate(folder)
    for m in MODES:
        if not m.endswith("-aura"):continue
        rows=compare([folder/(a+"-prefix.json") for a in (m.removesuffix("-aura"),m)])
        out[m]=rows
        for group in (None,"holdout"):
            print(m,group,[tuple(map(sum,zip(*(x["errors"][1:]for x in rows if (group is None or x["group"]==group) and x["metric"]==j))))for j in ("kills","dp","slots")])
    return out

if __name__=="__main__":
    folder=Path(sys.argv[2])
    task,name={"observe":(observe,"switch"),"audit":(audit,"switch_audit"),"score":(score,"switch_score")}[sys.argv[1]]
    dump(folder/(name+".json"),task(folder))
