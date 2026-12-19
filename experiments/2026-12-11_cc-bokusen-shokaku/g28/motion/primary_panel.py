"""Compare simulated chain events against an unpaused recording window."""
import sys,base64,tempfile
sys.path.insert(0,"g28/motion")
from cage_release import CASES,observe,Path,cv,f,counted,dump
from viewer import main,simulate

def export(n,mode,path):
    row=next(z for z in CASES if z[0]==n)
    obs=observe(row)
    _,_,start,end,_,_=row
    key=obs["key"]
    plan=f.plan_for(f.PANELS["ice"],key)
    record=Path("../../tmp/cc/seven/attempts")/("/".join(key.split("_")[1:])+".json")
    import json
    t={x["id"]:x["game_t"] for x in json.loads(record.read_text("utf-8-sig"))["rows"]}
    a,b=t["trago_again"],t["bird_sync"]
    images={}
    clock=[]
    cap=cv.VideoCapture(str(Path("../../tmp/cc")/obs["video"]))
    try:
        cap.set(1,start)
        for i in range(start,end):
            ok,im=cap.read()
            if not ok:raise ValueError(i)
            ok,jpg=cv.imencode(".jpg",im,[cv.IMWRITE_JPEG_QUALITY,94])
            if not ok:raise ValueError(i)
            images[i]="data:image/jpeg;base64,"+base64.b64encode(jpg).decode("ascii")
            clock.append([a+(b-a)*(i-start)/(end-start),i,i/8])
    finally:cap.release()
    result=simulate(plan,b,mode)
    if result["errors"]:raise ValueError(result["errors"])
    marks=[["録画 15体目",obs["kill"][0]]]
    labels={"chain_primary":"単体発動仮説","chain_impact":"跳躍命中","chain_miss":"跳躍消失","burst":"神経損傷爆発","cancel":"麻痺中断"}
    for e in result["log"]:
        if e["t"]>=a and e["event"] in labels:
            marks.append([labels[e["event"]]+" #"+str(e.get("target",e["id"])),e["t"]])
    kills=counted(result["log"])
    if len(kills)>=15 and kills[14]["t"]>=a:marks.append(["予測 15体目",kills[14]["t"]])
    if path.exists():raise FileExistsError(path)
    with tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp)/(key+".json")
        dump(src,plan)
        main(src,obs["video"][:-4],b,mode,str(path),window=dict(images=images,clock=clock,marks=marks,focus=obs["kill"][0]))
    html=path.read_text("utf8").replace("HPバーの消失は退場の推定。","撃破時刻はカウンターの切り替わりで推定。")
    path.write_text(html,"utf8")

if __name__=="__main__":export(int(sys.argv[1]),sys.argv[2],Path(sys.argv[3]))
