import sys
sys.path.insert(0,'g28/motion')
from ines_income import f,Path,json,conditional,simulate
groups={k:g for g,p in f.PANELS.items() for k in f.ev.observations(p)}
out={}
for k in json.loads(Path(__file__).with_name("ines_modes.json").read_text("utf8"))["labels"]:
    plan=conditional(f.plan_for(f.PANELS[groups[k]],k),k,"not_before")
    out[k]={}
    for mode in ("direct-hit","direct-hit-nearest"):
        r=simulate(plan,63,mode)
        if r["errors"]:raise ValueError(r["errors"])
        events=[x for x in r["log"] if x.get("name")==f.battle.INES]
        t=[x["t"] for x in events if x["event"]=="skill"][1]
        payments=[x["t"] for x in events if x["event"]=="attack_dp"]
        out[k][mode]=[sum(x<t for x in payments),sum(x>=t for x in payments)]
print(out)
Path(sys.argv[1]).write_text(json.dumps(out,indent=1),"utf8")
