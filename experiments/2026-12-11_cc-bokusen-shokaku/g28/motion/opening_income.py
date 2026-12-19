"""Measure opening Ines S2 payments with Closure S2 active."""
import sys
sys.path.insert(0,"g28/motion")
from ines_income import f,Path,json,conditional,simulate,read
from math import ceil

PARTS=("ines_s2","recover","income2","trago","stone","reset_center")

def first(k,plan):
    parts=read(k,PARTS)
    rows=[x for p in PARTS for x in parts[p]]
    start,stop=rows[0][0],rows[-1][0]
    costs=[e for e in plan["events"] if start<e["t"]<=stop and e["op"] in ("deploy","device")]
    spent=sum(e["cost"] for e in costs)
    wraps=[b for a,b in zip(rows,rows[1:]) if a[3]-b[3]>90]
    # Verify the fixed opening and isolate the known non-Ines income.
    if [e.get("name") for e in costs if e["op"]=="deploy"]!=[f.battle.WANG,f.battle.TRAG]:
        raise ValueError("different deployment sequence")
    if plan["loadout"][f.battle.CLOSURE]!=2:raise ValueError("Closure")
    wang=next(e for e in costs if e.get("name")==f.battle.WANG)
    refund=ceil(wang["cost"]*.4)
    # Count visible 2s Closure ticks. These must have DP transitions nearby.
    cast=next(e["t"] for e in plan["events"] if e["op"]=="skill" and e["name"]==f.battle.CLOSURE)
    ticks=[cast+i*2 for i in range(1,16) if start-.45<=cast+i*2<=stop]
    rises=[b for a,b in zip(rows,rows[1:]) if b[2]>a[2]]
    # A tick straddling the first frame can already be in the initial balance.
    if ticks[0]<start and not any(ticks[0]<=r[0]<=ticks[0]+.45 for r in rises):
        ticks=ticks[1:]
    nearby=[min(rises,key=lambda r:abs(r[0]-t-.2)) for t in ticks]
    if any(abs(t+.2-r[0])>.25 for t,r in zip(ticks,nearby)):
        raise ValueError("unobserved Closure tick")
    count=rows[-1][2]-rows[0][2]+spent-refund-len(wraps)-len(ticks)
    return dict(first=rows[0],last=rows[-1],wraps=wraps,rises=rises,spent=spent,refund=refund,
                expected_ticks=ticks,nearby=nearby,count=count)

def main(out):
    groups={k:g for g,p in f.PANELS.items() for k in f.ev.observations(p)}
    data={}
    for k in json.loads(Path(__file__).with_name("ines_modes.json").read_text("utf8"))["labels"]:
        plan=conditional(f.plan_for(f.PANELS[groups[k]],k),k,"not_before")
        obs=first(k,plan)
        row=data[k]=dict(obs=obs)
        for m in ("direct-ines","direct-nearest","direct-expiry","direct-income"):
            r=simulate(plan,26,m)
            if r["errors"]:raise ValueError(r["errors"])
            row[m]=[x for x in r["log"] if x.get("name")==f.battle.INES and x["event"] in
                    ("launch","attack_dp","impact","miss","launch_failed","interrupted","end")]
        print(k,obs["first"][2],obs["last"][2],len(obs["wraps"]),len(obs["expected_ticks"]),
              obs["count"],[sum(x["event"]=="attack_dp" for x in v) for m,v in row.items() if m!="obs"],
              round(max(abs(t+.2-r[0]) for t,r in zip(obs["expected_ticks"],obs["nearby"])),3),flush=True)
    out.write_text(json.dumps(data,ensure_ascii=False,indent=1),"utf8")

if __name__=="__main__":main(Path(sys.argv[1]))
