"""Upper lane temporal review of Mantra interruptions and consecutive kill signals."""
from chain_panel import Path,sys,f,conditional,window,embed,simulate,main,dump,read,tempfile
from cancel_window import trial

def export(k,report,mode,dest):
    if dest.exists():raise FileExistsError(dest)
    path,=[p for p in f.PANELS.values() if k in f.ev.observations(p)]
    p=conditional(f.plan_for(path,k),k,"not_before")
    obs=read(report)[k]
    data=[row for a in ("mantra_s3","check95","to107") for row in window(k,a,embed)
          if 94.5<=row[0]<=102.6]
    clock=[[s,j,j/30] for s,j,_,_ in data]
    images={j:jpg for _,j,_,jpg in data}
    times={j:s for s,j,_,_ in data}
    r=simulate(p,105.25,"direct-"+mode)
    if r["errors"]:raise ValueError(r["errors"])
    row=trial(r["log"],obs)
    marks=[]
    for n,(t,i) in enumerate(obs["cancels"],1):
        if abs(times[i]-t)>.001:raise ValueError(i)
        marks.append([f"録画 2580 ({n})",t])
    for n,(t,i) in enumerate(obs["kills"],10):
        marks.append([f"録画 {n}体目",t])
    for e in row["cancels"]:
        marks.append([f'予測 #{e["target"]} 中断 {e["value"]}',e["t"]])
    for e in row["history"]:
        if e["event"]=="burst" and 94.5<=e["t"]<=102.6:
            marks.append([f'予測 #{e["id"]} 損傷爆発',e["t"]])
    with tempfile.TemporaryDirectory() as temp:
        plan=Path(temp)/(k+"-"+mode+".json")
        dump(plan,p)
        main(plan,k,105.25,"direct-"+mode,str(dest),window=dict(clock=clock,images=images,marks=marks,focus=obs["cancels"][0][0]))
    html=dest.read_text("utf8").replace("録画8fps。補正はゲーム内1F単位。HPバーの消失は退場の推定。",
        "録画30fps。上段の2580は麻痺中断候補。予測の敵番号は録画からは特定できません。")
    dest.write_text(html,"utf8")

if __name__=="__main__":export(sys.argv[1],Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]))
