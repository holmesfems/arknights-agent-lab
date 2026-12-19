"""Compare matched launches. This measures model sensitivity, not accuracy."""
from viewer import simulate,traces,Path,sys,json
from collections import Counter

def audit(k,stop):
    def paths(mode):
        result=simulate(f"g28/ranged/A0{k}.json",stop,mode)
        return {(s["from"],s["to"],round(s["launch"],6)):s for s in traces(result["log"])
                if s.get("outcome")=="impact" and s["path"] and s["end"]<=stop and s["path"][-1][0]<s["end"]}
    flat=paths("new")
    depth=paths("3d")
    changed=[]
    hist=Counter()
    for key in sorted(flat.keys()&depth.keys()):
        s=depth[key]
        delta=round((s["end"]-flat[key]["end"])*30)
        hist[delta]+=1
        if delta:
            changed.append(dict(key=key,frames=delta,origin=s["path"][0][1],end=s["destination"]))
    return dict(flat=len(flat),depth=len(depth),matched=sum(hist.values()),delta=dict(hist),changed=changed)

if __name__=="__main__":
    data={k:audit(k,t) for k,t in [(3,113.55),(4,113.55),(5,117.99),(6,119.55)]}
    Path(sys.argv[1]).write_text(json.dumps(data,ensure_ascii=False,indent=1),"utf8")
    for k,v in data.items():print(k,v["flat"],v["depth"],v["matched"],v["delta"])

