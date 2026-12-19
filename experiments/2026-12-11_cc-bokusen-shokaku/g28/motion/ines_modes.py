"""Evaluate the Ines throw-to-slash transition on the same video frames."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import f,Path,json,window,conditional,np,configure


def observed(k,pairs):
    clock={i:t for t,i,*_ in window(k)}
    return [dict(kind=kind,images=[a,b],lo=clock[a],hi=clock[b],t=(clock[a]+clock[b])/2)
            for (a,b),kind in zip(pairs,("Attack","Combat"))]


def evaluate(plan,marks,mode):
    class Trial(f.Base):
        trace_motion=True
    b=configure(Trial,mode)(plan,False)
    r=b.run(103,[],30)
    if r["errors"]:raise ValueError(r["errors"][0])
    log=r["log"]
    attacks=[x for x in log if x.get("name")==f.battle.INES and x["event"]=="attack"]
    # Legacy pending shots have only scheduled release times. Never pair
    # a cancelled windup with the visible strike, even if it was closer.
    failed=[]
    active=None
    for x in log:
        if x.get("name")!=f.battle.INES:continue
        if x["event"]=="attack":
            active=x
        elif x["event"] in ("launch_failed","interrupted") and active:
            failed.append(active)
            active=None
        elif x["event"]=="launch":
            active=None
    attacks=[x for x in attacks if x not in failed]
    pairs=[]
    for mark in marks:
        x=min(attacks,key=lambda x:abs(mark["t"]-x["launch"]))
        attacks.remove(x)
        if abs(mark["t"]-x["launch"])>=.5:raise ValueError("unpaired")
        status=next((y for y in log if y["t"]>=x["t"] and y.get("name")==x["name"]
            and y["event"] in ("launch","interrupted","launch_failed","attack") and y is not x),None)
        if mode=="direct-ines" and (not status or status["event"]!="launch"):
            raise ValueError("unreleased attack")
        t=status["t"] if mode=="direct-ines" else x["launch"]
        pairs.append(dict(attack=x,release=t,scheduled_only=mode!="direct-ines",
                          error_F=round((t-mark["t"])*30,3),matched=x.get("anim")==mark["kind"]))
    kills=[e for e in log if e["event"]=="kill" and e["id"]<len(f.battle.DATA["spawns"])]
    return dict(pairs=pairs,failed=failed,kills=kills[9:11],binds=[x for x in log if x["event"]=="first_bind"],
                blocks=[x for x in log if x["event"]=="block" and x["name"]==f.battle.INES and x["t"]>90])


def main(out):
    groups={k:g for g,p in f.PANELS.items() for k in f.ev.observations(p)}
    labels=json.loads(Path(__file__).with_suffix(".json").read_text("utf8"))["labels"]
    data={}
    for k,frames in labels.items():
        plan=conditional(f.plan_for(f.PANELS[groups[k]],k),k,"not_before")
        marks=observed(k,frames)
        row=data[k]=dict(marks=marks,group=groups[k])
        for mode in ("direct-pulse","direct-ines"):
            row[mode]=evaluate(plan,marks,mode)
        print(k,[(round(x["t"],3),p["attack"]["anim"],p["error_F"]) for x,p in zip(marks,row["direct-ines"]["pairs"])],
              [x["t"] for x in row["direct-ines"]["blocks"][:2]])
    for mode in ("direct-pulse","direct-ines"):
        for j in (0,1):
            items=[v[mode]["pairs"][j] for v in data.values()]
            print(mode,j,np.percentile([abs(x["error_F"]) for x in items],[50,90]),
                  sum(x["matched"] for x in items) if mode=="direct-ines" else "scheduled")
    out.write_text(json.dumps(data,ensure_ascii=False,indent=1),"utf8")


if __name__=="__main__":main(Path(sys.argv[1]))

