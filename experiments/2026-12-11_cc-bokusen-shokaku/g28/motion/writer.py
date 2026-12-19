"""Measure writer reach at the visual markers. Do not alter targeting."""
from motion_clock import recording
from viewer import f, panel, json, sys, Path
from math import dist
def replay(k,stop,enabled):
    class Probe(f.Base):
        apk_motion=enabled
        def hostile(self,e):
            u=self.units.get(f.battle.TRAG)
            if e["name"]=="挟潮・来" and u:
                history.append(dict(t=self.t,source=e["id"],pos=e["pos"],target=u["pos"],
                    radius=e["radius"],distance=dist(e["pos"],u["pos"]),stealth=u["p"].get("stealth",False)))
            super().hostile(e)
    history=[]
    clock={i:t for t,i,_ in recording(panel,f"G3A0{k}")}
    obs=next(x for x in json.loads(Path("g28/ranged/measure.json").read_text("utf8")) if x["label"]=="Writer" and x["run"]==k)
    t=clock.get(obs["start"])
    b=Probe(f.build(k),False)
    r=b.run(stop,[],30)
    return dict(run=k,release=t,contact=clock.get(obs["end"]),end=b.t,
        nearest=min(history,key=lambda h:h["distance"]),
        release_state=min(history,key=lambda h:(abs(h["t"]-t),h["distance"])) if t is not None else None,
        launches=[e for e in r["log"] if e["event"]=="writer"])
if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps({mode:[replay(k,stop,mode=="new") for k,stop in [(3,113.55),(4,113.55),(5,117.99)]] for mode in ["old","new"]},indent=1),"utf8")
