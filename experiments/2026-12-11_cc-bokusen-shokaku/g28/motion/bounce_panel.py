from chain_panel import Path,sys,f,conditional,window,embed,simulate,main,dump,read,tempfile
from bounce_audit import GAPS,link

def export(k,report,mode,dest):
    if dest.exists():raise FileExistsError(dest)
    path,=[p for p in f.PANELS.values() if k in f.ev.observations(p)]
    p=conditional(f.plan_for(path,k),k,"not_before")
    t,i=read(report)[k]["edges"]["12"]
    data=[row for row in window(k,"to107",embed) if abs(row[0]-t)<1.95]
    clock=[[s,j,j/30] for s,j,_,_ in data]
    images={j:jpg for _,j,_,jpg in data}
    times={j:s for s,j,_,_ in data}
    assert abs(times[i]-t)<.001
    r=simulate(p,105.25,"direct-"+mode)
    if r["errors"]:raise ValueError(r["errors"])
    row=link(r["log"])
    marks=[["録画 12体目・3281",t],["録画 2983",times[i+GAPS[k]]],["予測 12体目",row["kill"]["t"]]]
    for x in (row["previous"],row.get("second")):
        if x and x["event"]=="hit":
            marks.append([f'予測 {x["nominal"]:.0f}（×{x["burst_multiplier"]}・HP減少 {x["amount"]:.0f}）',x["t"]])
    with tempfile.TemporaryDirectory() as temp:
        plan=Path(temp)/(k+".json")
        dump(plan,p)
        main(plan,k,105.25,"direct-"+mode,str(dest),window=dict(clock=clock,images=images,marks=marks,focus=t))
    html=dest.read_text("utf8").replace("録画8fps。補正はゲーム内1F単位。HPバーの消失は退場の推定。",
        "録画30fps。12体目の撃破と赤い数字の初出を比較。跳躍の弾種は仮説です。")
    dest.write_text(html,"utf8")

if __name__=="__main__":export(sys.argv[1],Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]))
