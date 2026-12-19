"""Diagnostic only. Vary movement wait for all fish and preserve existing gate waits."""
import sys
sys.path.insert(0,"g28/motion")
from escort_hits import Path,json,conditional,f,np
from battle_stage import FISH
from modes import configure
from cage_window import predict,assess
from escort_motion import project

def probe(plan,marks,cage,delay,mode):
    class Trial(f.Base):
        trace_motion=True
        def spawn(self,i,*args,**kwargs):
            super().spawn(i,*args,**kwargs)
            actor=self.enemies[i]
            if actor["name"]==FISH:
                actor["_wait"]+=delay/30
    b=configure(Trial,mode)(plan,False)
    r=b.run(120,[110.3,117.2],30)
    l=r["log"]
    hits=[x for x in l if x["event"]=="impact" and x.get("name")==f.battle.TRAG
          and 116<x["t"]<117.5]
    frames=r["frames"]
    fish=sorted(e["pos"][0] for e in frames[0]["enemies"].values() if e["name"]==FISH)
    edge=assess(cage,predict(l,cage["start"][0],cage["end"][0]))
    return dict(errors=r["errors"],fish=fish,cage=edge,
                third=project(hits[0]["pos"])-marks[2][2] if len(hits)==1 and marks[2] else None,
                burst=[(x["t"],x["id"]) for x in l if x["event"]=="burst" and 110<x["t"]<118],
                cancels=[(x["t"],x.get("id"),x.get("reason")) for x in l
                         if x["event"]=="cancel" and 113<x["t"]<117])

if __name__=="__main__":
    cages=json.loads(Path("g28/motion/cage_v2.json").read_text("utf8"))
    marks=json.loads(Path(sys.argv[1]).read_text("utf8"))
    plans={k:conditional(f.plan_for(p,k),k,"not_before") for p in f.PANELS.values()
           for k in f.ev.observations(p) if k in marks}
    out={}
    for delay in map(int,sys.argv[4:]):
        out[delay]=rows={k:probe(plans[k],marks[k],cages[k],delay,sys.argv[3]) for k in marks}
        print(delay,sum(not v["errors"] for v in rows.values()),
              [sum(len(v["cage"])>i and abs(v["cage"][i])<=5 for v in rows.values()) for i in range(3)],
              np.round(np.percentile([abs(v["third"]) for v in rows.values() if v["third"] is not None],[50,90]),2),
              rows["D02"]["cage"],flush=True)
    Path(sys.argv[2]).write_text(json.dumps(out,ensure_ascii=False,indent=1),"utf8")

