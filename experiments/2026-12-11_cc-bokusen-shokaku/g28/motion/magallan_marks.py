"""G3 and panel first volley measurements, independent of the simulation."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import panel,Path,json,window,np,f
from viewer import simulate

def crop(im):
    return int((im[244:287,494:547].min(axis=2)>228).sum())

def flashes(samples):
    marks=[]
    for j,(t,i,_,strength) in enumerate(samples):
        # Allow confirmation before the peak if pause cuts off the flash.
        supported=any(abs(t-samples[h][0])<.06 and samples[h][3]>=120
                      for h in (j-1,j+1) if 0<=h<len(samples))
        if strength>=300 and supported and (not marks or t-marks[-1][0]>.45):
            marks.append([t,i])
    return marks

def measure(k):
    rows=[json.loads(s) for s in (panel.FILM/k/"index.jsonl").read_text("utf-8-sig").splitlines()]
    idx=next(i for i,r in enumerate(rows) if r["id"]=="mag")
    a,b=rows[idx:idx+2]
    start=a["game_t"]
    shift=b.get("gauge_s",start)-start
    samples=window(k,"mag",crop)+window(k,"to59",crop)
    marks=flashes(samples)
    return dict(t=start,end=samples[-1][0],shift=shift,marks=marks,elapsed=[round((t-start-shift)*30,2) for t,i in marks])

def audit():
    groups={k:g for g,p in f.PANELS.items() for k in f.ev.observations(p)}
    keys=list(json.loads(Path("g28/motion/ines_modes.json").read_text("utf8"))["labels"])
    data={}
    for k in ["G3A05","G3A03","G3A04","G3A06"]+keys:
        r=data[k]=measure(k)
        r["group"]=groups.get(k,"repeat")
        print(k,r["group"],r["elapsed"],flush=True)
        p=f.build(int(k[-1])) if k.startswith("G3") else f.plan_for(f.PANELS[groups[k]],k)
        for m in ["wang-entry","mag-attack","mag-entry"]:
            s=simulate(p,62.41,"direct-"+m)
            l=[x["t"] for x in s["log"] if x["event"]=="launch" and x["name"]==f.battle.MAG]
            r[m]=dict(shots=l,errors=s["errors"][:1])
            if s["errors"] or len(r["marks"])>len(l):continue
            for clock,offset in [("hud",0),("relative",r["shift"])]:
                r[m][clock]=[round((t-o+offset)*30,3) for t,(o,i) in zip(l,r["marks"])]
    return data

def summary(data):
    for group in ["all","holdout"]:
        for m in ["wang-entry","mag-attack","mag-entry"]:
            for clock in ["hud","relative"]:
                v=[e for r in data.values() if group in ("all",r["group"]) for e in r[m].get(clock,[])]
                if v:print(group,m,clock,len(v),np.percentile(np.abs(v),[50,90]).round(2))
if __name__=="__main__":
    data=audit()
    summary(data)
    Path(sys.argv[1]).write_text(json.dumps(data,indent=1),"utf8")
