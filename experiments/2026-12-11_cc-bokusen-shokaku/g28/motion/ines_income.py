"""Independent Ines S2 count from signed DP and gauge resets between spending events."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import window,hud,panel,json,Path,f,conditional,np
from viewer import simulate

PARTS=("ines_again","post_birds","pre_stone","horse_start","mag","to59")
MODES=("direct-ines","direct-carry","direct-interval","direct-nearest","direct-expiry","direct-income")

def read(k,parts=PARTS):
    cfg=hud.hud_config(json.loads((panel.ROOT/'knowledge/profiles/mumu-cn.json').read_text("utf8")))
    tmp=hud.load_templates(cfg.get("template_dir"))
    def sample(im):
        raw=hud.read_digits(im,cfg["boxes"]["cost_digits"],tmp,min_h=24)
        if not raw or not raw.isdigit():return None
        # The one-digit minus is centred to the left of the number.
        minus=im[644,1514:1536].min(axis=1).mean()>175
        gauge=int((im[678,1450:].min(axis=1)>180).sum())
        return (-1 if minus else 1)*int(raw),gauge
    return {part:[[t,i,*pair] for t,i,_,pair in window(k,part,sample) if pair] for part in parts}

def measure(parts,events):
    rows=[r for a in PARTS for r in parts[a]]
    costs=[x for x in events if rows[0][0]<x["t"]<=rows[-1][0] and x["op"] in ("deploy","device")]
    spent=sum(x["cost"] for x in costs)
    wraps=[b for a,b in zip(rows,rows[1:]) if a[3]-b[3]>90]
    transitions=[b for a,b in zip(rows,rows[1:]) if a[2]!=b[2]]
    count=rows[-1][2]-rows[0][2]+spent-len(wraps)
    # In this interval there is no concurrent continuous skill income.
    # Refuse hidden spending or unmatched resets rather than guessing a shot.
    drops=[a[2]-b[2] for a,b in zip(rows,rows[1:]) if a[2]>b[2]]
    if drops!=[x["cost"] for x in costs]:raise ValueError(("spending",drops,costs))
    gains=[b for a,b in zip(rows,rows[1:]) for _ in range(b[2]-a[2])]
    for wrap in wraps:
        closest=min(gains,key=lambda x:abs(x[0]-wrap[0]))
        if abs(closest[0]-wrap[0])>.15:raise ValueError(("gauge",wrap,closest))
        gains.remove(closest)
    return dict(first=rows[0],last=rows[-1],wraps=wraps,transitions=transitions,costs=costs,count=count,gains=gains)

def trial(plan,mode):
    r=simulate(plan,63,mode)
    if r["errors"]:raise ValueError(r["errors"][0])
    log=r["log"]
    skills=[x["t"] for x in log if x.get("name")==f.battle.INES and x["event"]=="skill"]
    start=skills[1]
    events=[x for x in log if x.get("name")==f.battle.INES and x["t"]>=start]
    shots=[]
    active=False
    for x in events:
        if x["event"]=="attack":
            active=x["t"]<start+12
        elif x["event"]=="launch" and active:
            shots.append(dict(launch=x["t"],target=x["target"],impact=None,paid=None))
            active=False
        elif x["event"] in ("impact","miss") and shots:
            # For these single-target S2 samples verify no unresolved overlap.
            candidates=[s for s in shots if s["target"]==x["target"] and "result" not in s]
            if len(candidates)>1:raise ValueError("ambiguous projectile")
            if candidates:
                candidates[0]["result"]=x["event"]
                if x["event"]=="impact":candidates[0]["impact"]=x["t"]
    for x in events:
        if x["event"]!="attack_dp":continue
        key=x.get("phase","launch")
        s,=[s for s in shots if s[key]==x["t"]]
        if s["paid"] is not None:raise ValueError("duplicate payment")
        s["paid"]=x["t"]
    return shots

def main(out):
    groups={k:g for g,p in f.PANELS.items() for k in f.ev.observations(p)}
    data={}
    for k in json.loads(Path(__file__).with_name("ines_modes.json").read_text("utf8"))["labels"]:
        plan=conditional(f.plan_for(f.PANELS[groups[k]],k),k,"not_before")
        parts=read(k)
        obs=measure(parts,plan["events"])
        shots={m:trial(plan,m) for m in MODES}
        data[k]=dict(group=groups[k],obs=obs,parts=parts,shots=shots)
        print(k,obs["first"],obs["last"],len(obs["wraps"]),obs["count"],[len(y) for y in shots.values()],flush=True)
    out.write_text(json.dumps(data,ensure_ascii=False),"utf8")
    for m in MODES:
        for field in ("launch","impact","paid"):
            delta=[30*(gain[0]-s[field]) for v in data.values()
                   for gain,s in zip(v["obs"]["gains"],v["shots"][m]) if s[field] is not None]
            if delta:print(m,field,len(delta),np.percentile(np.abs(delta),[50,90]),np.median(delta))

if __name__=="__main__":main(Path(sys.argv[1]))
