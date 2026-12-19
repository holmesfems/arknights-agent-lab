"""Independent recording window for Ines normal projectile onset after the second S2."""
import sys
from pathlib import Path
sys.path.insert(0,"g28/motion")
from counter_wave import f,json,window,conditional,np,cv
from viewer import simulate

def crop(im):
    p=im[155:220,658:707].astype(np.int16)
    return int(((p[:,:,0]-p[:,:,1]>60)&(p[:,:,2]>105)).sum())

def observe(k,action):
    return [(t,i,c) for t,i,_,c in window(k,action,crop)]

def measure(series):
    marks=[]
    for j,(t,i,n) in enumerate(series[:-1]):
        if n<160 or series[j+1][2]<160:continue
        if marks and t-marks[-1]["t"]<.4:continue
        marks.append(dict(t=t,image=i,pixels=n))
    return marks

def predict(plan,mode,series):
    r=simulate(plan,series[-1][0]+.2,mode)
    if r["errors"]:raise ValueError(r["errors"])
    return [x for x in r["log"] if x["event"]=="launch" and x["name"]==f.battle.INES
            and series[0][0]<=x["t"]<=series[-1][0]]

if __name__=="__main__":
    groups={k:g for g,p in f.PANELS.items() for k in f.ev.observations(p)}
    keys=json.loads(Path(__file__).with_name("ines_modes.json").read_text("utf8"))["labels"]
    action=sys.argv[2]
    if action not in ("closure_again","mountain"):raise ValueError(action)
    rows={k:observe(k,action) for k in keys}
    data={}
    for k,series in rows.items():
        if action=="mountain":
            # Restrict observation to the three normal throws before the camera pans.
            series=[s for s in series if s[0]>90.9]
        marks=measure(series)
        plan=conditional(f.plan_for(f.PANELS[groups[k]],k),k,"not_before")
        sims={m:predict(plan,m,series) for m in sys.argv[3:]}
        data[k]=dict(group=groups[k],marks=marks,predictions=sims)
        print(k,[round(x["t"],2) for x in marks], [len(v) for v in sims.values()])
    for mode in sys.argv[3:]:
        errors=[30*(x["t"]-y["t"]) for k,v in data.items() if k not in ("A05","D02") and
                len(v["marks"])==len(v["predictions"][mode])
                for x,y in zip(v["predictions"][mode],v["marks"])]
        if errors:print(mode,len(errors),np.percentile(np.abs(errors),[50,90]))
    Path(sys.argv[1]).write_text(json.dumps(data,ensure_ascii=False),"utf8")

