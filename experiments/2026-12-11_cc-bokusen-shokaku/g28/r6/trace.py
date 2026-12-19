"""Trace position and path changes at game times, without altering the tick grid."""
import json
from compare_r6 import mechanics, out, TRAG

times = [60,80,90,96,100,100.3,104,108,110,112,113.55,116,117.99,119.55]
results = {}
for mode in ("r5","field","full"):
    mechanics.install(mode)
    results[mode] = {}
    for k,end in [(3,113.55),(4,113.55),(5,117.99),(6,119.55)]:
        plan = json.loads((out.parent/"ranged"/f"A0{k}.json").read_text("utf8"))
        run = mechanics.shoal.simulate(plan,end,samples=[t for t in times if t<=end],hz=30)
        assert not run["errors"] and run["frames"][-1]["as_of"] == end
        results[mode][k] = [
            dict(t=f["t"],as_of=f["as_of"],trago=f["units"].get(TRAG,{}).get("pos"),
                 writers={i:e["pos"] for i,e in f["enemies"].items() if e["name"]=="挟潮・来"})
            for f in run["frames"]]
(out/"trace.json").write_text(json.dumps(results,ensure_ascii=False,indent=1),"utf8")
