"""Opening S2 visual audit. Pixel criteria and video windows never enter the engine."""
from motion_clock import recording
from viewer import f, panel, Path, sys, json
from statistics import median
from math import ceil
import cv2

def flashes(folder,lo,hi):
    groups=[]
    for t,i,_ in recording(panel,folder.name):
        if not lo<=t<hi:continue
        path=folder/f"{i}.jpg"
        im=cv2.imread(str(path))
        if im is None or im.shape!=(540,960,3):raise ValueError(path)
        b,g,r=im[63:137,426:459].astype(int).transpose(2,0,1)
        count=int(((b>180)&(r>150)&(b-g>50)).sum())
        if count>=60:
            if not groups or t-groups[-1][-1][0]>.2:groups.append([])
            groups[-1].append([t,i,count])
    return [dict(t=g[0][0],frame=g[0][1],length=len(g),peak=max(x[2] for x in g))
            for g in groups if len(g)>=3 and max(x[2] for x in g)>300]

def inputs(k):
    label=f"G3A{k:02}"
    rows=[json.loads(line) for line in (panel.FILM/label/"index.jsonl").read_text("utf-8-sig").splitlines()]
    ops={x["gesture"]["id"]:x["prediction"] for x in json.loads(Path("g3/mapping.json").read_text("utf8")) if "gesture" in x}
    plan=json.loads(Path("g28/ranged/A05.json").read_text("utf8"))
    plan["events"]=[]
    dp={}
    for row in rows:
        if row["game_t"]>=26:break
        if row.get("error"):raise ValueError(row["id"])
        if row["op"] not in ("run","until"):
            plan["events"].append(dict(ops[row["id"]],t=row["game_t"]))
        if row.get("cost") is not None:dp[row["game_t"]]=row["cost"]
    return plan,dp

def summary(v):
    a=sorted(map(abs,v))
    if not v:return None
    return dict(n=len(a),median=round(median(a),3),p90=round(a[ceil(.9*len(a))-1],3),mae=round(sum(a)/len(a),3))

def compare(plan,dp,flashes,mode):
    class Trial(f.Base):
        trace_motion=True
    from modes import configure
    configure(Trial,mode)
    b=Trial(plan,False)
    r=b.run(26,sorted(dp),30)
    log=r["log"]
    marker="attack" if mode=="old" else "launch"
    attacks=[dict(t=e["launch"] if marker=="attack" else e["t"],
                  target=e["targets"][0] if marker=="attack" else e["target"])
             for e in log if e["event"]==marker and e.get("name")=="イネス" and 12<=e["t"]<26]
    # Match by ordinal within each burst. Never substitute a closer neighbouring shot.
    def bursts(items):
        groups=[]
        for x in items:
            if not groups or x["t"]-groups[-1][-1]["t"]>1.5:groups.append([])
            groups[-1].append(x)
        return groups
    errors=[]
    intervals=[]
    for pred,obs in zip(bursts(attacks),bursts(flashes)):
        delta=[round((a["t"]-b["t"])*30,3) for a,b in zip(pred,obs)]
        errors+=delta
        intervals+=[round(y-x,3) for x,y in zip(delta,delta[1:])]
    cost=[[x["t"],x["dp"],dp[x["t"]]] for x in r["frames"] if x["t"] in dp and x["t"]>=12]
    return dict(attacks=attacks,counts=[len(g) for g in bursts(attacks)],observed=[len(g) for g in bursts(flashes)],
                launch=summary(errors),interval=summary(intervals),frame_error=errors,interval_error=intervals,
                dp=cost,cost_error=summary([p-o for t,p,o in cost]),errors=r["errors"][:1],
                end=b.t,kills=b.kills)

if __name__=="__main__":
    results={}
    for k in [5,3,4,116]:
        p,dp=inputs(k)
        marks=flashes(panel.OUT/f"G3A{k:02}",12,26)
        results[k]=dict(plan=p,marks=marks)
        for mode in ("old","3d","release"):
            x=compare(p,dp,marks,mode)
            results[k][mode]=x
            print(k,mode,x["observed"],x["counts"],x["launch"],x["interval"],x["cost_error"],x["errors"])
    Path(sys.argv[1]).write_text(json.dumps(results,ensure_ascii=False,indent=1),"utf8")
