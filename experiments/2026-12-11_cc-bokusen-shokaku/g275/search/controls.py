"""Counterfactual controls, no readback from the actual battles."""
from finalists import finalists
from explore import CASES, BASE, HERE, b, read, save, original
from copy import deepcopy
import inscription

def perturbations():
    raw=original("D02")
    yield "D02",raw
    p=finalists()["bridge"]
    yield "bridge",p
    for key in ("no_warp","old_position","old_timing","old_cast","late_mag","no_drone"):
        q=deepcopy(p)
        stones=iter(e["t"]for e in raw["events"] if e.get("value")=="Stone" and e["t"]<44)
        for e in q["events"][:]:
            if key=="no_warp" and e.get("pos")==[0,2]:q["events"].remove(e)
            if key=="old_position" and e["op"]=="deploy":
                if e["name"]==b.WANG:e["pos"]=[1,1]
                if e["name"]==b.MANTRA:e["pos"]=[2,1]
            if key=="old_timing" and e.get("value")=="Stone" and e["t"]<44:e["t"]=next(stones)
            if key=="old_cast" and e.get("name")==b.TRAG and e["t"]>100:e["t"]=105.3
            if key=="late_mag" and e.get("name")==b.MAG and e["t"]>100:e["t"]=131
            if key=="no_drone" and e.get("value")=="Drone":q["events"].remove(e)
        q["events"].sort(key=lambda e:e["t"])
        yield key,q

def evidence(m,p,key):
    r=m.simulate(dict(p,model=CASES[key]),210,samples=[38,42,45.3,47,120,130,140,150])
    prefix=[e for e in r["log"] if e["t"]<60 and (e.get("target")==0 or e.get("source")==0 or e["event"]=="kill" and e["id"]<3)]
    deaths=[e for e in r["log"] if e["event"]=="death" and not e["name"].startswith(b.CAGE)]
    positions=[(f["as_of"],{i:e for i,e in f["enemies"].items() if i in ("0","18","19","30")}) for f in r["frames"]]
    return dict(result=m.brief(r),early=prefix,deaths=deaths,fish=positions)

if __name__=="__main__":
    out={n:{mname+"-"+key:evidence(m,p,key) for key in ("C","product","double") for mname,m in (("core",b),("plus",inscription))}for n,p in perturbations()}
    save("controls.json",out)
    for n,d in out.items():
        print(n,[(k,v["result"].get("score",{}).get("defense"),v["result"]["through"],[e["name"] for e in v["deaths"][:2]])for k,v in d.items()])
