"""Local review window with both recorded popups and calculated pre-cap damage."""
from chain_display import Path,sys,f,conditional,cv,window,simulate,FILMS,impacts,counted
from archive_g3 import dump,read
from viewer import main
import base64,tempfile

def embed(im):
    ok,jpg=cv.imencode(".jpg",cv.resize(im,(960,540)),[cv.IMWRITE_JPEG_QUALITY,94])
    if not ok:raise ValueError("encoding failed")
    return "data:image/jpeg;base64,"+base64.b64encode(jpg).decode("ascii")

def export(k,report,mode,dest):
    if dest.exists():raise FileExistsError(dest)
    if k not in FILMS:raise ValueError(k)
    path,=[p for p in f.PANELS.values() if k in f.ev.observations(p)]
    p=conditional(f.plan_for(path,k),k,"not_before")
    obs=read(report)[k]["obs"]
    data=window(k,"trago_again",embed)+window(k,"horse_again",embed)
    clock=[[t,i,i/30] for t,i,_,_ in data]
    images={i:jpg for _,i,_,jpg in data}
    r=simulate(p,110,"direct-"+mode,True)
    if r["errors"]:raise ValueError(r["errors"])
    marks=[["録画 "+str(x["label"]),x["t"]] for x in obs["marks"] if x["t"]>=106.1]
    marks.append(["録画 15体目",obs["kill"][0]])
    for e in impacts(r["log"],106.1,109.5):
        marks.append([f'予測 {e["nominal"]:.0f}（HP減少 {e["effective"]:.0f}）',e["t"]])
    kills=counted(r["log"])
    if len(kills)>=15:marks.append(["予測 15体目",kills[14]["t"]])
    with tempfile.TemporaryDirectory() as temp:
        plan=Path(temp)/(k+".json")
        dump(plan,p)
        main(plan,k,110,"direct-"+mode,str(dest),window=dict(clock=clock,images=images,
             marks=marks,focus=obs["kill"][0]))
    html=dest.read_text("utf8").replace("録画8fps。補正はゲーム内1F単位。HPバーの消失は退場の推定。",
        "録画30fps。上段の赤い数字と撃破表示を照合。停止前後は時計に誤差があります。")
    dest.write_text(html,"utf8")

if __name__=="__main__":export(sys.argv[1],Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]))
