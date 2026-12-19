"""Audit the first upper lane S3 hits on the shared opening. No nearest-shot substitutions."""
from motion_clock import recording
from viewer import f,panel,Path,sys,json
from modes import configure
from sequence import summary
import cv2

def cues(k):
    folder=panel.OUT/f"G3A{k:02}"
    marks=[]
    for t,i,_ in recording(panel,folder.name):
        if not 38.9<t<43.5:continue
        im=cv2.imread(str(folder/f"{i}.jpg"))
        def signal(roi):
            b,g,r=roi.astype(int).transpose(2,0,1)
            return int(((b>222)&(g>148)&(r>165)&(b>g+12)).sum())
        a=signal(im[125:162,428:462])
        b=signal(im[65:128,483:654])
        if a>=300 and (not marks or t-marks[-1]["cast"]>.65):
            marks.append(dict(cast=t,frame=i))
        if marks and b>=200 and .05<t-marks[-1]["cast"]<.5 and "contact" not in marks[-1]:
            marks[-1].update(contact=t,end=i)
    return marks

def chart(k):
    folder=panel.FILM/f"G3A{k:02}"
    rows=[json.loads(s) for s in (folder/"index.jsonl").read_text("utf-8-sig").splitlines()]
    ops={r["gesture"]["id"]:r["prediction"] for r in json.loads(Path("g3/mapping.json").read_text("utf8")) if "gesture" in r}
    plan=json.loads(Path("g28/ranged/A05.json").read_text("utf8"))
    plan["events"]=[dict(ops[r["id"]],t=r["game_t"]) for r in rows if r["game_t"]<44 and r["op"] not in ("run","until")]
    return plan

def trial(plan,mode):
    class Probe(f.Base):trace_motion=True
    configure(Probe,mode)
    b=Probe(plan,False)
    r=b.run(44,[],30)
    assert not r["errors"], r["errors"]
    hit=[]
    for e in r["log"]:
        if e["event"]=="attack" and e["name"]==f.battle.TRAG and 38.9<e["t"]<43.5:
            hit.append(dict(start=e["t"],target=e["targets"][0]))
        if hit and e["event"]=="hit" and e.get("source")==f.battle.TRAG and e.get("kind")=="arts" and e["target"]==hit[-1]["target"]:
            hit[-1]["impact"]=e["t"]
        if hit and e["event"]=="impact" and e.get("name")==f.battle.TRAG and e["target"]==hit[-1]["target"]:
            hit[-1]["position"]=e["pos"]
    return hit

def audit():
    rows={}
    for k in (5,3,4,116):
        marks=cues(k)
        plan=chart(k)
        rec=rows[k]=dict(observed=marks,skill=next(a["t"] for a in plan["events"] if a.get("name")==f.battle.TRAG and a["op"]=="skill"))
        for mode in ("old","release","direct","direct-writer","direct-retry"):
            seq=rec[mode]=trial(plan,mode)
            for x,y in zip(seq,marks):
                x["cast_error"]=round((x["start"]-y["cast"])*30,3)
                if "contact" in y and "impact" in x:
                    x["impact_error"]=round((x["impact"]-y["contact"])*30,3)
                    x["upper"]=abs(x["position"][1])<.5
    return rows
if __name__=="__main__":
    data=audit()
    for mode in ("old","release","direct","direct-writer","direct-retry"):
        matches=[x for r in data.values() for x in r[mode] if "impact_error" in x]
        print(mode,len(matches),sum(x["upper"] for x in matches),summary([x["impact_error"] for x in matches]))
    Path(sys.argv[1]).write_text(json.dumps(data,ensure_ascii=False,indent=1),"utf8")
