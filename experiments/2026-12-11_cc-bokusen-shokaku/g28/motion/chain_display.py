"""Upper lane damage popup and HUD audit. Read-only, independent of battle decisions."""
from pathlib import Path
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import window,cv,np,f,conditional
from archive_target import change,counted
from archive_g3 import dump
from archive_scores import distribution
from viewer import simulate

FILMS=("D02","D03","A05","G01","F01","A04","C01")
MODES=("tile","tile-primary","imprint-nerve","nerve-primary","local-expose","local-primary")

def region(im):
    b,g,r=im[52:154,593:714].astype(np.int16).transpose(2,0,1)
    return ((r>130)&(r-g>58)&(r-b>78)).astype("uint8")

def collect(k):
    return window(k,"trago_again",region)+window(k,"horse_again",region)

def templates(rows):
    masks={i:m for _,i,_,m in rows}
    refs={2983:masks[5602][26:56,15:99],3281:masks[5656][30:60,31:106]}
    return {n:[cv.resize(m,None,fx=s,fy=s,interpolation=cv.INTER_NEAREST)
               for s in (.8,.9,1,1.1)] for n,m in refs.items()}

def group(rows):
    groups=[]
    for t,i,d,m in rows:
        if m[:72].sum()<240:continue
        if not groups or i!=groups[-1][-1][1]+1:groups.append([])
        groups[-1].append((t,i,m))
    return [g for g in groups if len(g)>=2]

def observe(rows,refs):
    marks=[]
    for g in group(rows):
        series=[{n:round(max(float(cv.matchTemplate(m,x,cv.TM_CCORR_NORMED).max())
                    for x in patterns),3) for n,patterns in refs.items()} for _,_,m in g]
        scores={n:max(s[n] for s in series) for n in refs}
        label=max(scores,key=scores.get) if max(scores.values())>=.65 else None
        start=next((j for j,s in enumerate(series) if label and s[label]>=.65),0)
        marks.append(dict(t=g[start][0],frame=g[start][1],onset=g[0][1],
                          length=len(g),scores=scores,label=label))
    last=change([x for x in rows if x[0]>107.3])
    return dict(marks=marks,kill=last)

def impacts(log,lo,hi):
    out=[]
    for x,y in zip(log,log[1:]):
        if not (x["event"]=="chain_impact" and lo<=x["t"]<hi):continue
        if not (abs(x["pos"][0]-3)<.8 and x["pos"][1]<1.5):continue
        if y["event"]!="hit" or y["target"]!=x["target"] or y["source"]!=f.battle.MANTRA or y["t"]!=x["t"]:
            raise ValueError((x,y))
        out.append(dict(t=x["t"],release=x["release"],id=x["target"],pair=x["pair"],nominal=y["nominal"],effective=y["amount"]))
    return out

def trial(plan,mode,obs):
    r=simulate(plan,110,"direct-"+mode)
    if r["errors"]:raise ValueError(r["errors"])
    log=r["log"]
    kills=counted(log)
    kill=kills[14] if len(kills)>14 else None
    shots=impacts(log,106.1,109.5)
    signals=[x for x in obs["marks"] if 106.1<=x["t"]<109.5]
    for x,y in zip(shots,signals):
        x.update(error=round(30*(x["t"]-y["t"]),3),same=round(x["nominal"])==y["label"])
    prior=sum(x["t"]<105.3 for x in kills)
    return dict(shots=shots,kill=kill,prior=prior,error=round(30*(kill["t"]-obs["kill"][0]),3)
                if kill and obs["kill"] else None)

def audit():
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    refs=templates(collect("D02"))
    data={}
    for k in FILMS:
        obs=observe(collect(k),refs)
        p=conditional(f.plan_for(paths[k],k),k,"not_before")
        data[k]=dict(obs=obs,models={m:trial(p,m,obs) for m in MODES})
        print(k,[(x["frame"],x["label"],x["scores"])for x in obs["marks"]],obs["kill"],flush=True)
    return data

def report(data):
    for m in MODES:
        results=[v["models"][m] for v in data.values()]
        shots=[x for row in results for x in row["shots"]]
        print(m,len(shots),sum(x.get("same",False) for x in shots),
              distribution([x["error"] for x in shots if "error" in x]),
              distribution([v["error"]for v in results if v["error"] is not None]))
if __name__=="__main__":
    result=audit()
    dump(Path(sys.argv[1]),result)
    report(result)

