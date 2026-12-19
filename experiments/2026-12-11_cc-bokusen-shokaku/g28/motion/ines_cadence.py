"""Use visible flash intervals as a proxy for Ines S2 cadence, never as hit labels."""
import sys
sys.path.insert(0,"g28/motion")
from counter_wave import f,Path,json,window,conditional,np,cv
from viewer import simulate

MODES=("direct-ines","direct-carry","direct-interval","direct-nearest")

def peaks(k):
    def crop(im):
        p=cv.resize(im[90:410,566:780],(107,160))[10:70,58:85]
        return int(np.count_nonzero((p[:,:,2]>180)&(p[:,:,0]>220)))
    series=[(t,i,n) for a in ("ines3","mag_wait","mantra","knife","mountain")
            for t,i,_,n in window(k,a,crop)]
    return [(t,i,n) for t,i,n in series if n>300 and
            (n,-t)==max((m,-u) for u,j,m in series if abs(t-u)<.31)]

def trial(plan,mode):
    r=simulate(plan,103,mode)
    if r["errors"]:raise ValueError(r["errors"][0])
    events=[x for x in r["log"] if x.get("name")==f.battle.INES]
    start=[x["t"] for x in events if x["event"]=="skill"][2]
    active=False
    shots=[]
    for x in events:
        if x["event"]=="attack":
            active=start<=x["t"]<start+12
        elif x["event"]=="launch" and active:
            shots.append(x)
            active=False
        elif x["event"] in ("interrupted","launch_failed"):active=False
    kills=[x["t"] for x in r["log"] if x["event"]=="kill" and x["id"]<len(f.battle.DATA["spawns"])]
    return dict(start=start,shots=shots,kills=kills[9:11])

def main(out):
    groups={k:g for g,p in f.PANELS.items() for k in f.ev.observations(p)}
    labels=json.loads(Path(__file__).with_name("ines_modes.json").read_text("utf8"))["labels"]
    data={}
    for k in labels:
        plan=conditional(f.plan_for(f.PANELS[groups[k]],k),k,"not_before")
        marks=peaks(k)
        row=data[k]=dict(marks=marks,group=groups[k])
        for mode in MODES:
            row[mode]=trial(plan,mode)
        print(k,groups[k],len(marks),np.rint(np.diff([x[0] for x in marks])*30).astype(int).tolist(),
              [(len(row[m]["shots"]),row[m]["kills"]) for m in MODES],flush=True)
    # Compare identical ordinals only. A missing pulse can shift every later index.
    for mode in MODES:
        complete=[row for row in data.values() if len(row["marks"])==18
                  and all(len(row[m]["shots"])>=18 for m in MODES)]
        if not complete:continue
        errors=np.array([[30*(mark[0]-shot["t"]) for mark,shot in
                         zip(row["marks"],row[mode]["shots"])] for row in complete])
        print(mode,len(complete),"peak",np.percentile(abs(errors),[50,90]),
              "interval",np.percentile(abs(np.diff(errors)),[50,90]))
    out.write_text(json.dumps(data,ensure_ascii=False,indent=1),"utf8")

if __name__=="__main__":main(Path(sys.argv[1]))
