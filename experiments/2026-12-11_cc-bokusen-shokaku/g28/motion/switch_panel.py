from chain_panel import Path,sys,f,conditional,window,embed,simulate,main,dump,read,tempfile
from ines_switch import sequence

def export(k,report,mode,dest):
    if dest.exists():raise FileExistsError(dest)
    path,=[p for p in f.PANELS.values() if k in f.ev.observations(p)]
    p=conditional(f.plan_for(path,k),k,"not_before")
    obs=read(report)[k]
    data=window(k,"closure_again",embed)
    clock=[[s,j,j/30] for s,j,_,_ in data]
    times={j:s for s,j,_,_ in data}
    images={j:jpg for _,j,_,jpg in data}
    r=simulate(p,76,"direct-"+mode)
    if r["errors"]:raise ValueError(r["errors"])
    row=sequence(r["log"],obs)
    marks=[]
    for i,x in enumerate(obs["launches"][:3],1):
        marks.append([f'録画 {i}発目'+(' 推定' if x["uncertain"] else ''),x["t"]])
        marks.append([f'軌跡 {i}発目'+(' 右へ変化' if obs["switch"]==i else ''),times[x["frame"]+5]])
    for i,x in enumerate(row["launches"][:3],1):
        if x["t"]>=clock[0][0]:marks.append([f'予測 {i}発目 → #{x["target"]}',x["t"]])
    for x in row["bindings"]:
        if clock[0][0]<=x["t"]<=clock[-1][0]:marks.append([f'初撃拘束 #{x["target"]}',x["t"]])
    with tempfile.TemporaryDirectory() as temp:
        plan=Path(temp)/(k+"-"+mode+".json")
        dump(plan,p)
        main(plan,k,76,"direct-"+mode,str(dest),window=dict(clock=clock,images=images,marks=marks,
             focus=times[obs["launches"][1]["frame"]+5]))
    html=dest.read_text("utf8").replace("録画8fps。補正はゲーム内1F単位。HPバーの消失は退場の推定。",
        "録画30fps。イネスの発射から5コマ後の軌跡を比較。右への移動は標的変更の候補です。")
    dest.write_text(html,"utf8")
if __name__=="__main__":export(sys.argv[1],Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]))
