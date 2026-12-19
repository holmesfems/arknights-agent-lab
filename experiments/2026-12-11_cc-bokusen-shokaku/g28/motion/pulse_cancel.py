"""Visual timing of Magallan stops and red damage indicators. Offline only."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import window,Path,np,json,f,conditional
from hp_switch import bars
from viewer import simulate
from sequence import summary

def red(im):
    b,g,r=im[102:135,568:700].astype(np.int16).transpose(2,0,1)
    return int((r-np.maximum(b,g)>80).sum())

def groups(samples):
    out=[]
    for t,i,_,n in samples:
        if n<=190:continue
        if not out or i!=out[-1][-1][1]+1:out.append([])
        out[-1].append([t,i,n])
    return [dict(t=g[0][0],frame=g[0][1],length=len(g),peak=max(v for t,i,v in g))
            for g in out if len(g)>=3]

def track(samples):
    # Largest y belongs to the trailing bar. Exclude the short bar of the captive.
    signal=[(t,i,max((y for x,y,w,h in a if w>=60),default=None)) for t,i,_,a in samples]
    def level(lo,hi):
        return float(np.median([y for t,i,y in signal if lo<t<hi and y is not None]))
    before,after=level(83.45,84.15),level(85.05,85.3)
    if not before-after>8:raise ValueError((before,after))
    def first(limit):
        for j,(t,i,y) in enumerate(signal[:-2]):
            if t>84.15 and signal[j+2][1]==i+2 and all(
                    a is not None and abs(a-limit)<=1 for _,_,a in signal[j:j+3]):
                return t
        raise ValueError(limit)
    return dict(before=before,after=after,stop=first(after),points=signal)

def collect():
    names=json.loads(Path("g28/motion/ines_modes.json").read_text("utf8"))["labels"]
    out={}
    for k in names:
        samples=window(k,"mantra_s3",red)
        marks=groups(samples)
        motion=track(window(k,"mag_wait",bars))
        out[k]=dict(marks=marks,motion=motion,window=[samples[0][0],samples[-1][0]],
                    clear=len(marks)==2 and all(10<=g["length"]<=17 for g in marks))
        print(k,motion["stop"],[(g["t"],g["length"]) for g in marks],flush=True)
    return out

def evaluate(observed,modes):
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    results={}
    for m in modes:
        records={}
        pulse=[]
        matched=[]
        matched_first=[]
        count=0
        for k,v in observed.items():
            lo,hi=v["window"]
            p=conditional(f.plan_for(paths[k],k),k,"not_before")
            r=simulate(p,hi,m)
            if r["errors"]:raise ValueError(r["errors"])
            releases=[e for e in r["log"] if e["event"]=="cancel" and lo<=e["t"]<=hi]
            stops=[e["t"] for e in r["log"] if e["event"]=="pulse" and e["binding"]]
            if not stops:raise ValueError(k)
            stop=min(stops,key=lambda t:abs(t-v["motion"]["stop"]))
            pulse.append(30*(stop-v["motion"]["stop"]))
            records[k]=dict(cancels=releases,pulse=stop)
            if not v["clear"]:continue
            if releases:matched_first.append(30*(releases[0]["t"]-v["marks"][0]["t"]))
            if len(releases)!=len(v["marks"]):continue
            count+=1
            matched.extend(30*(e["t"]-g["t"]) for e,g in zip(releases,v["marks"]))
        scores=dict(stop=summary(pulse),clear=sum(x["clear"] for x in observed.values()),
                    count_match=count,first=summary(matched_first),paired=summary(matched))
        print(m,scores,flush=True)
        results[m]=dict(records=records,scores=scores)
    return results

if __name__=="__main__":
    out=Path(sys.argv[1])
    obs=collect()
    out.write_text(json.dumps(obs,indent=1),"utf8")
    trial=evaluate(obs,sys.argv[3:])
    Path(sys.argv[2]).write_text(json.dumps(trial,indent=1),"utf8")

