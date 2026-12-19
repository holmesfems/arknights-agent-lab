"""Post-hoc two-region comparison and HUD 2 to 3 transition on the frozen visual subset."""
import sys
sys.path.insert(0,"g28/motion")
from archive_g3 import read,Path,dump,MODES
from counter_wave import window,cv,np
from archive_scores import distribution
from viewer import simulate,f

def counted(log):
    return [e for e in log if e["event"]=="kill" and e["id"]<len(f.battle.DATA["spawns"])]

def contacts(log,trials):
    # An elemental kill can precede and suppress the arts damage log.
    for i,trial in enumerate(trials):
        end=trials[i+1]["start"] if i+1<len(trials) else 44
        events=[e for e in log if trial["start"]<=e["t"]<end and e["event"]=="impact"
                and e.get("name")==f.battle.TRAG and e.get("target")==trial["target"]]
        if len(events)==1:
            yield dict(trial,impact=events[0]["t"],position=events[0]["pos"])
        else:
            yield {}

def light(im):
    small=cv.resize(im,(960,540))
    def score(q):
        b,g,r=q.astype(int).transpose(2,0,1)
        return int(((b>222)&(g>148)&(r>165)&(b>g+12)).sum())
    return score(small[144:191,368:421]),score(small[65:128,483:654])

def classify(rows,start):
    # Apply the same cut to both regions. Flag overlapping or absent detections.
    hits={}
    for t,i,_,signals in rows:
        if .05<t-start<.5:
            for label,value in zip(("near","upper"),signals):
                if value>=200:hits.setdefault(label,[t,i])
    return hits

def change(rows):
    digits=np.stack([d.min(2).astype(float) for t,i,d,_ in rows])
    refs=np.stack([np.median(z,axis=0) for z in (digits[:5],digits[-5:])])
    if np.mean(abs(refs[0]-refs[1]))<2:return None
    labels=[int(abs(refs-x).mean(axis=(1,2)).argmin()) for x in digits]
    for j in range(3,len(rows)-2):
        if labels[j-3:j+3]==[0,0,0,1,1,1] and rows[j+2][1]-rows[j-3][1]==5:
            return rows[j][:2]
    return None

def audit(k,case,marks):
    first=window(k,"stone5",light)
    rows=first+window(k,"stone6",light)
    observations=[classify(rows,x["cast"]) for x in marks["observed"]]
    kill=change(first)
    record=dict(contacts=observations,third=kill)
    for mode in MODES:
        r=simulate(case["plan"],44,mode)
        kills=counted(r["log"])
        shots=[]
        for trial,obs in zip(contacts(r["log"],marks[mode]),observations):
            if "position" not in trial or "impact" not in trial or len(obs)!=1:
                shots.append(None)
                continue
            zone="upper" if abs(trial["position"][1])<.5 else "near" if abs(trial["position"][0]-3)<1 and .5<=trial["position"][1]<2 else "other"
            actual,=obs
            shots.append(dict(expected=actual,predicted=zone,target=trial["target"],
                              error=30*(trial["impact"]-obs[actual][0])))
        record[mode]=dict(shots=shots,kill=kills[2] if len(kills)>=3 else None,
                           error=30*(kills[2]["t"]-kill[0]) if len(kills)>=3 and kill else None)
    return record

if __name__=="__main__":
    data=read(Path(sys.argv[1]))
    out={k:audit(k,data[k],marks) for k,marks in read(Path(sys.argv[2])).items()}
    dump(Path(sys.argv[3]),out)
    for k,v in out.items():
        print(k,v["third"],[list(x) for x in v["contacts"]],v["direct-tile"]["error"])
    for m in MODES:
        xs=[x for v in out.values() for x in v[m]["shots"] if x]
        matches=[x for x in xs if x["expected"]==x["predicted"]]
        print(m,len(xs),len(matches),distribution([x["error"]for x in matches]),
              distribution([x[m]["error"]for x in out.values() if x[m]["error"] is not None]))

