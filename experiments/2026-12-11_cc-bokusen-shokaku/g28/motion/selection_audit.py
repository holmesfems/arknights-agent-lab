"""Compare projectile selection, scaled enemy delays and observed HUD events."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import f,json,Path,conditional,window,counters
from viewer import simulate
from observed import compare
from mantra_phase import collect,pulses,trial,NOT_TRAIN,summary

MODES=("direct-income","direct-select","direct-swing","direct-combined","direct-fill","direct-frames","direct-ceiling")

def incident(plan,mode):
    r=simulate(plan,139,mode)
    events=[x for x in r["log"] if 70<=x["t"]<=91 and (
        x["event"] in ("hostile_cycle","aim","cancel","kill","lock","paralyze","launch_failed","attack_dp")
        or x["event"]=="hit" and x.get("source")==f.battle.MANTRA)]
    return dict(errors=r["errors"],events=events)

def audit():
    d=f.PANELS["ice"]
    key=next(k for k in f.ev.observations(d) if k.startswith("ice_bb9fbe"))
    plan=f.plan_for(d,key)
    groups={k:g for g,p in f.PANELS.items() for k in f.ev.observations(p)}
    labels=json.loads(Path(__file__).with_name("ines_modes.json").read_text("utf8"))["labels"]
    hud=counters({k:window(k) for k in labels})
    marks={k:pulses(collect(k)) for k in NOT_TRAIN}
    out=dict(incident=key,hud=hud)
    for mode in (sys.argv[2:] or MODES):
        row=out[mode]=dict(incident=incident(plan,mode),counters={})
        row["markers"]={k:trial(k,m,mode) for k,m in marks.items()}
        row["samples"]=[compare(k,t,mode) for k,t in [(3,113.55),(4,113.55),(5,117.99),(6,119.55)]]
        for k in labels:
            p=conditional(f.plan_for(f.PANELS[groups[k]],k),k,"not_before")
            r=simulate(p,103,mode)
            if r["errors"]:raise ValueError(r["errors"])
            kills=[x for x in r["log"] if x["event"]=="kill" and x["id"]<len(f.battle.DATA["spawns"])]
            row["counters"][k]=dict(kills=kills[9:11],changes=[x for x in r["log"]
                if x["event"]=="lock" and x["targets"]!=x["initial"]])
        print(mode,summary([e for v in row["markers"].values() for e in v["error"]]),
              row["samples"][2].get("launch"),row["samples"][2].get("impact"),flush=True)
        for n in (10,11):
            errors=[30*(v["kills"][n-10]["t"]-hud[k]["events"][n]["first"][0])
                    for k,v in row["counters"].items() if n in hud[k]["events"] and len(v["kills"])>n-10]
            print(n,summary(errors),flush=True)
    return out
if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(audit(),ensure_ascii=False,indent=1),"utf8")
