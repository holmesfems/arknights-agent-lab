from chain_panel import Path,sys,f,conditional,window,embed,simulate,main,dump,read,tempfile
from ines_transition import extract

def export(k,report,mode,dest):
    if dest.exists():raise FileExistsError(dest)
    path,=[p for p in f.PANELS.values() if k in f.ev.observations(p)]
    p=conditional(f.plan_for(path,k),k,"not_before")
    obs=read(report)[k]
    data=[r for r in window(k,"mountain",embed) if r[0]>=90]
    clock=[[s,j,j/30] for s,j,_,_ in data]
    images={j:jpg for _,j,_,jpg in data}
    r=simulate(p,95,"direct-"+mode)
    if r["errors"]:raise ValueError(r["errors"])
    row=extract(r["log"],obs)
    marks=[]
    for i,x in enumerate(obs,1):
        if x["frame"] not in images:raise ValueError(x)
        marks.append([f"録画 通常弾{i}",x["t"]])
        if "contact" in x:marks.append([f"録画 着弾候補{i}",x["contact"]])
    marks.append(["予測 S2終了",row["end"]])
    for i,x in enumerate(row["shots"],1):
        for field,label in (("launch","発射"),("impact","着弾")):
            event=x[field]
            if event and event["t"]<=data[-1][0]:
                marks.append([f'予測 {label if event["event"]!="miss" else "失敗"}{i} → #{event["target"]}',event["t"]])
    with tempfile.TemporaryDirectory() as temp:
        plan=Path(temp)/(k+"-"+mode+".json")
        dump(plan,p)
        main(plan,k,95,"direct-"+mode,str(dest),window=dict(clock=clock,images=images,marks=marks,focus=obs[0]["t"]))
    html=dest.read_text("utf8").replace("録画8fps。補正はゲーム内1F単位。HPバーの消失は退場の推定。",
        "録画30fps。イネスの通常弾の初出と命中光を比較。3発目の着弾は他の光が重なり判定保留。")
    dest.write_text(html,"utf8")
if __name__=="__main__":export(sys.argv[1],Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]))
