"""Manually verified frames. No observation is used by the combat model."""
from chain_display import FILMS,conditional,f,simulate,counted,dump,Path,sys,distribution,window,np,cv
from archive_g3 import read
from bounce_audit import link
from chain_prefix import digit,templates,collect
import primary_score as ps

FRAMES={
"D02":[5260,5287,5367,5424],"D03":[5239,5269,5343,5406],
"A05":[5229,5256,5332,5392],"G01":[5199,5226,5302,5362],
"F01":[5199,5226,5299,5362],"A04":[5218,5221,5327,5366],
"C01":[5268,5271,5372,5416]}
MODES=("tile-bounce","nerve-bounce","local-bounce")

def observe(dest):
    refs=templates(collect("D02"))
    sheets=[]
    out={}
    for k in FILMS:
        rows=[x for act in ("mantra_s3","check95","to107") for x in window(k,act,lambda im:im[76:145,575:715].copy())]
        lookup={i:(t,im) for t,i,_,im in rows}
        if len(lookup)!=len(rows):raise ValueError(k)
        sheets.append(np.hstack([lookup[i+j][1] for i in FRAMES[k] for j in (-1,0,1)]))
        # All seven clips start at nine. Include the units digit for 9 -> 10.
        all_refs=np.concatenate(([np.median([digit(x[2]) for x in rows[:6]],axis=0)],refs))
        labels=[int(np.abs(all_refs-digit(x[2])).mean(axis=(1,2)).argmin())+9 for x in rows]
        edges={}
        for j in range(3,len(rows)-2):
            n=labels[j]
            if 10<=n<=12 and labels[j-3:j+3]==[n-1]*3+[n]*3:
                if n in edges:raise ValueError((k,n))
                edges[n]=rows[j][:2]
        print(k,edges)
        out[k]=dict(cancels=[[lookup[i][0],i] for i in FRAMES[k]],kills=[edges[n] for n in (10,11,12)])
    if not cv.imwrite(str(dest),np.vstack(sheets)):raise ValueError(dest)
    return out

def matches(events,marks,limit=5):
    # Equal values only. For sorted timestamps the earliest feasible match
    # leaves the maximal number of observations available for later events.
    predicted=[x["t"] for x in events if x["value"]==2580]
    n=0
    for t,_ in marks:
        while predicted and (t-predicted[0])*30>limit+1e-5:predicted.pop(0)
        if predicted and (predicted[0]-t)*30<=limit+1e-5:
            n+=1
            predicted.pop(0)
    return n

def trial(log,obs):
    kills=counted(log)
    cancels=[]
    for x,y in zip(log,log[1:]):
        if x["event"]!="cancel" or not 94.5<=x["t"]<100.75:continue
        if abs(x["pos"][0]-3)>=.8 or x["pos"][1]>=1.5:continue
        if y["event"]!="hit" or y["source"]!=f.battle.MANTRA or y["target"]!=x["id"]:raise ValueError((x,y))
        cancels.append(dict(t=x["t"],target=x["id"],aim=x["target"],pos=x["pos"],value=round(y["nominal"])))
    for c,(t,_) in zip(cancels,obs["cancels"]):c["error"]=round(30*(c["t"]-t),3)
    row=link(log)
    actor=row["kill"]["id"]
    history=[x for x in log if x.get("id")==actor and x["event"] in ("nerve","burst","block","cancel") and 72<x["t"]<=row["kill"]["t"]]
    return dict(cancels=cancels,kills=kills[9:12],link=row,history=history,matches=matches(cancels,obs["cancels"]),
        errors=[round(30*(x["t"]-y[0]),3) for x,y in zip(kills[9:12],obs["kills"])])

def audit(obs):
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    out={}
    for m in MODES:
        results=out[m]={}
        for k in FILMS:
            p=conditional(f.plan_for(paths[k],k),k,"not_before")
            r=simulate(p,105.25,"direct-"+m)
            if r["errors"]:raise ValueError(r["errors"])
            results[k]=trial(r["log"],obs[k])
        a=list(results.values())
        c=[x for v in a for x in v["cancels"]]
        print(m,len(c),sum(x["value"]==2580 for x in c),sum(v["link"].get("match",False) for v in a),
            [round(distribution([v["errors"][j] for v in a])["mean"],2) for j in range(3)],
            [round(v["errors"][2]) for v in a],flush=True)
    return out

if __name__=="__main__":
    folder=Path(sys.argv[2])
    if sys.argv[1]=="observe":dump(folder/"cancel_obs.json",observe(folder/"cancel.jpg"))
    elif sys.argv[1]=="score":
        ps.MODES=("tile",)+MODES
        dump(folder/"cancel_score.json",ps.evaluate(folder))
    elif sys.argv[1]=="audit":dump(folder/"cancel_audit.json",audit(read(folder/"cancel_obs.json")))
    else:raise ValueError(sys.argv[1])
