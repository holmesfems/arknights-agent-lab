"""Compare raw and continuous elapsed time across recorded HUD re-anchors."""
from ines_clock import f,conditional,simulate,window,fade,gray,np,cv,dump,Path,sys
from counter_wave import panel,json

def steps(rows,origin,segment):
    # segment denotes the action that precedes a video window. A re-anchor
    # is recorded on the following action but applies at the window start.
    ids=[r["id"] for r in rows]
    i,j=ids.index(origin),ids.index(segment)
    if j<i or j+1>=len(rows):raise ValueError("missing clock boundary")
    return [(a["id"],b["id"],round(b["gauge_s"]-a["game_t"],6))
            for a,b in zip(rows[i:j+1],rows[i+1:j+2]) if "gauge_s" in b]

def observe(rows,mag,normal,refs):
    shift=steps(rows,"ines_again","mag")
    shift2=steps(rows,"ines_again","to59")
    begin=next(x["game_t"] for x in rows if x["id"]=="ines_again")
    result=dict(start=begin,steps=shift,normal_steps=shift2)
    try:
        j=fade([float(im[76:102,109:150,0].mean()) for _,_,_,im in mag])
    except ValueError:
        result["fade_missing"]=True
    else:
        t,i=mag[j][:2]
        result.update(end=t,end_frame=i,duration=30*(t-begin-12),
                      continuous_duration=30*(t-begin-12-sum(x[2] for x in shift)))
    hits=[]
    for t,i,_,im in normal[:13]:
        roi=gray(im)[39:81,151:187]
        p=max(float(cv.matchTemplate(roi,r,cv.TM_CCOEFF_NORMED).max()) for r in refs)
        if p>.80:hits.append([t,i,p])
    result["candidates"]=hits
    if len(hits)==1:
        result.update(shot=hits[0][0],continuous=hits[0][0]-sum(x[2] for x in shift2))
    return result

def collect():
    def crop(im):return im[90:330,530:790].copy()
    refs=[gray(window(k,"to59",crop)[j][-1])[43:76,158:180] for k,j in (("D02",2),("D03",1),("A04",8))]
    cases={}
    for group,p in f.PANELS.items():
        for k in f.ev.observations(p):
            row=cases[k]=dict(group=group)
            src=panel.FILM/k/"index.jsonl"
            if not src.exists():
                row["skip"]="no film index"
                continue
            rows=[json.loads(s) for s in src.read_text("utf-8-sig").splitlines()]
            if not {"ines_again","mag","to59"}<={r["id"] for r in rows}:
                row["skip"]="missing segment"
                continue
            try:
                row.update(observe(rows,window(k,"mag",crop),window(k,"to59",crop),refs))
            except (ValueError,AssertionError,StopIteration) as e:
                row["skip"]=repr(e)
                continue
            if "shot" not in row:continue
            for m in ("local-bounce","local-bounce-transition"):
                r=simulate(conditional(f.plan_for(p,k),k,"not_before"),61,"direct-"+m)
                if r["errors"]:
                    row[m]=dict(errors=r["errors"])
                    continue
                log=[x for x in r["log"] if x.get("name")==f.battle.INES]
                end=next((x["t"] for x in log if x["event"]=="end" and x["t"]>55),None)
                t=next((x["t"] for x in log if x["event"]=="launch" and end and x["t"]>=end),None)
                if t:row[m]=dict(t=t,end=end,raw=30*(t-row["shot"]),elapsed=30*(t-row["continuous"]))
    return cases

def summary(cases):
    for g in ("all","additional","holdout"):
        a=[v for k,v in cases.items() if g=="all" or v["group"]==g or
           (g=="additional" and k not in ("D02","D03","A05","G01","F01","A04","C01","A01","A03"))]
        def metric(s):
            return [len(s),*np.round(np.percentile(np.abs(s),[50,90]),2).tolist()] if s else []
        print(g,[metric([v[key] for v in a if key in v]) for key in ("duration","continuous_duration")])
        for m in ("local-bounce","local-bounce-transition"):
            print(m,[metric([v[m][key] for v in a if key in v.get(m,{})]) for key in ("raw","elapsed")])

if __name__=="__main__":
    cases=collect()
    dump(Path(sys.argv[1]),cases)
    summary(cases)

