"""Report sensitivity to HUD clock re-anchoring. No simulation inputs are modified."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import panel,json,np,Path

def audit(data):
    out={}
    for k,v in data.items():
        rows=[json.loads(s) for s in (panel.FILM/k/"index.jsonl").read_text("utf-8-sig").splitlines()]
        i=next(i for i,x in enumerate(rows) if x["id"]=="ines_again")
        j=next(i for i,x in enumerate(rows) if x["id"]=="to59")
        shifts=[(a["game_t"],b["gauge_s"]-a["game_t"]) for a,b in zip(rows[i:j],rows[i+1:j+1]) if "gauge_s" in b]
        raw=[]
        local=[]
        for x,s in zip(v["obs"]["gains"],v["shots"]["direct-income"]):
            delta=x[0]-s["paid"]
            raw.append(delta*30)
            local.append((delta-sum(d for t,d in shifts if x[0]>=t+d))*30)
        out[k]=dict(group=v["group"],shifts=shifts,raw=raw,local=local)
    for group in ("all","holdout"):
        for name in ("raw","local"):
            samples=[x for v in out.values() if group=="all" or v["group"]==group for x in v[name]]
            print(group,name,len(samples),np.percentile(np.abs(samples),[50,90]))
    return out

if __name__=="__main__":
    d=audit(json.loads(Path(sys.argv[1]).read_text("utf8")))
    Path(sys.argv[2]).write_text(json.dumps(d,indent=1),"utf8")

