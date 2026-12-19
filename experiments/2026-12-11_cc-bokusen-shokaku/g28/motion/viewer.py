"""Export local g28 view with the existing r7 template and movie clock."""
from motion_clock import recording
from pathlib import Path
import importlib.util, json, sys
sys.path.insert(0,"g28/ranged")
import flight_study as f
spec=importlib.util.spec_from_file_location("panel","r7/compare.py")
panel=importlib.util.module_from_spec(spec)
spec.loader.exec_module(panel)

def simulate(plan, until, enabled, frames=False):
    class Trial(f.Base):
        trace_motion=True
    from modes import configure
    configure(Trial,("new" if enabled else "old") if isinstance(enabled,bool) else enabled)
    b=Trial(plan if isinstance(plan,dict) else json.loads(Path(plan).read_text("utf8")),False)
    return b.run(until,panel.samples(0,until) if frames else [],30)

def traces(log):
    active={}
    shots=[]
    bolts={}
    chains={}
    moving={}
    for e in log:
        kind=e["event"]
        if kind=="chain_launch":
            key=e["release"],e["id"],e["leg"]
            s=dict(start=e["t"],launch=e["t"],end=1e9,to=e["target"],anim="Bounce",
                   destination=e["destination"],path=[[e["t"],e["pos"]]])
            s["from"]=e["name"] if e["leg"]==1 else e["id"]
            moving[key]=s
            shots.append(s)
        elif kind in ("chain_flight","chain_impact","chain_miss") and (e["release"],e["id"],e["leg"]) in moving:
            key=e["release"],e["id"],e["leg"]
            if kind=="chain_flight":
                moving[key]["path"].append([e["t"],e["pos"]])
            else:
                moving.pop(key).update(end=e["t"],destination=e["pos"],outcome=kind)
        elif kind=="chain_release" and e["delay"]>0:
            # Both hits use fixed delays. Only the second leg travels between enemies.
            chains[e["t"],e["id"],e["target"]]=dict(
                start=e["t"]+e["delay"], launch=e["t"]+e["delay"], end=e["t"]+2*e["delay"],
                origin=e["pos"], destination=e["destination"], to=e["target"], anim="Chain")
        elif kind in ("chain_impact","chain_miss"):
            key=e["release"],e["id"],e["pair"]
            s=chains.get(key)
            if s is None:continue
            if e["leg"]==1:
                s["from"]=e["id"]
                if kind=="chain_impact":s["origin"]=e["pos"]
                s["start"]=s["launch"]=e["t"]
                shots.append(s)
            else:
                s.update(end=e["t"],outcome=kind)
                del chains[key]
        elif kind=="writer" and e.get("velocity"):
            bolt=dict(start=e["t"],launch=e["t"],end=e["due"],to=e["target"],
                      path=[[e["t"],e["pos"]]],destination=e["destination"])
            bolt["from"]=e["id"]
            bolts[e["id"],e["t"]]=bolt
            shots.append(bolt)
        elif "bolt" in e:
            bolt=bolts.get((e["source"],e["bolt"]))
            if not bolt:continue
            if kind=="writer_flight":
                bolt["path"].append([e["t"],e["pos"]])
                bolt.update(end=e["due"],destination=e["destination"])
            elif kind in ("impact","miss"):
                bolt.update(end=e["t"],outcome=kind,destination=e["pos"])
        elif kind=="attack" and e.get("velocity"):
            for target in e["targets"]:
                shot=dict(start=e["t"],launch=e["launch"],end=1e9,to=target,path=[])
                shot["from"]=e["name"]
                if "anim" in e:shot["anim"]=e["anim"]
                shots.append(shot)
                active.setdefault((e["name"],target),[]).append(shot)
        elif kind=="lock":
            for target in set(e["initial"])-set(e["targets"]):
                queue=active.get((e["name"],target),[])
                for s in queue[:]:
                    if not s["path"]:
                        s.update(end=e["t"],outcome="reselected")
                        queue.remove(s)
            for target in e["targets"]:
                if target not in e["initial"]:
                    shot=dict(start=e["t"],launch=e["t"],end=1e9,to=target,path=[])
                    shot["from"]=e["name"]
                    shots.append(shot)
                    active.setdefault((e["name"],target),[]).append(shot)
        elif kind in ("interrupted","launch_failed"):
            for key,queue in active.items():
                if key[0]==e["name"]:
                    for s in queue[:]:
                        if not s["path"]:
                            s["end"]=e["t"]
                            queue.remove(s)
        elif kind in ("launch","flight","impact","miss"):
            queue=active.get((e.get("name"),e["target"]))
            if not queue:continue
            if kind in ("miss","impact"):
                done=queue.pop(0)
                done["end"]=e["t"]
                done["outcome"]=kind
                if "pos" in e:done["destination"]=e["pos"]
            elif kind=="launch":
                shot=next(s for s in queue if not s["path"])
                shot["destination"]=e["destination"]
                shot["path"].append([e["t"],e["pos"]])
            else:
                s=next((s for s in queue if s["path"] and s["path"][-1][0]<e["t"]),None)
                if s:s["path"].append([e["t"],e["pos"]])
    return shots

def height_view(html,mode):
    """Display the actual sampled xyz path. The z scale is illustrative."""
    html=html.replace("g28 APK","g28 APK "+mode)
    html=html.replace("線と光点は予定時刻から補間した目安で、実弾道やモーションは未計算。",
                      "標的の番号札は前隙中が黄、飛行中が水色。小さい点が実座標。追尾弾は計算経路、経路のない攻撃は補間で表示。")
    html=html.replace("({from,to,anim:e.anim,start:e.t","({from,to,origin:e.pos,destination:e.destination,anim:e.anim,start:e.t")
    start=html.index("  const a=s.path?")
    stop=html.index("  active.push(",start)
    html=html[:start]+"""
  const xy=p=>{const [x,y]=pos(p);return [x,y-38*(p[2]||0)]};
  const xyz=s.path?.findLast(row=>row[0]<=t)?.[1];
  const origin=s.path?.[0]?.[1]??s.origin;
  // Follow the current centre during aiming, never the future impact point.
  const live=typeof s.to==='number'?f.enemies[s.to]?.pos:null;
  const dest=live&&s.destination?[live[0],live[1],s.destination[2]??0]:s.destination;
  const a=origin&&!pre?xy(origin):locate(F[frame(Math.min(t,s.launch))],s.from);
  const b=dest?xy(dest):locate(f,s.to);
  let height='';
  if(a&&b){
    ctx.strokeStyle=col;ctx.setLineDash(pre?[4,5]:[]);ctx.lineWidth=2;
    ctx.beginPath();ctx.moveTo(...a);
    if(!pre&&s.path)for(const [at,p] of s.path)if(at<=t)ctx.lineTo(...xy(p));
    ctx.lineTo(...b);ctx.stroke();ctx.setLineDash([]);ctx.lineWidth=1;
    const q=pre?0:Math.min(1,(t-s.launch)/(s.end-s.launch));
    const p=xyz??(origin&&dest?origin.map((x,j)=>x+q*(dest[j]-x)):null);
    if(p?.length===3){
      const [x,y]=xy(p),ground=pos(p);
      ctx.strokeStyle='#bac8da';ctx.beginPath();ctx.moveTo(...ground);ctx.lineTo(x,y);ctx.stroke();
      ball(...ground,3,'#53677d');ball(x,y,5,col);
      height='　z '+p[2].toFixed(2)+' → '+dest[2].toFixed(2);
    }else ball(a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q,5,col)
  }
""" + html[stop:]
    html=html.replace(" const active=[];", " const active=[],aimed=new Map();").replace(
        "  active.push((pre?", """  if(typeof s.to==='number'){
    const dot=dots.find(d=>d.id===s.to);
    if(dot)aimed.set(dot,pre?gold:mint);
  }
  active.push((pre?""").replace(
        " $('shots').textContent=", """ for(const [d,col] of aimed){
  const [x,y]=locate(f,d.id);
  ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(d.x,d.y);ctx.strokeStyle=col;ctx.lineWidth=2;ctx.stroke();
  ctx.beginPath();ctx.arc(d.x,d.y,17,0,Math.PI*2);ctx.stroke();ctx.lineWidth=1;
  ball(d.x,d.y,14,col);label(d.id,d.x,d.y,ink,15);bar(f.enemies[d.id],d.x,d.y+15,30,col);
  ball(x,y,4,col)
 }
 $('shots').textContent=""")
    return html.replace("+'　開始 '+fmt(s.start)","+height+'　開始 '+fmt(s.start)").replace(
        "同期は録画", ("高さは仮説値。地面0、高台0.4、飛行はPrefabの正値または1.2。" if mode=="direct-altitude"
         else "高さは仮説値。地面0、高台0.4、飛行1.2。")+"灰色の点は地面への投影。同期は録画")



def main(plan,film,until,mode="direct-contact3",local_output=None,hp_observations=None,window=None):
    r=simulate(plan,until,mode,True)
    if film and window is None:
        panel.recording(panel.FILM/film)  # Populate R7 images, ignore its 1x-only timestamps.
    clock=window["clock"] if window is not None else (recording(panel,film) if film else [])
    film_path=(panel.OUT/film).resolve().as_uri() if local_output and film else film
    ink=[dict(e,event=e["op"]) for e in r["stage_events"]
         if "id" in e and e["op"] in ("write_start","write_cancel","write","write_end")]
    data=dict(frames=r["frames"],log=r["log"]+ink,paths=traces(r["log"]),clock=clock,film=film_path,
              tiles=[row[:4] for row in f.battle.DATA["tiles"]],errors=r["errors"],
              name=Path(plan).stem,status=r.get("status",r.get("outcome","")),preset=False)
    html=Path("r7/compare.html").read_text("utf8").replace("R7","g28 APK")
    # An offset is in game frames. One such frame spans five 30fps images at 0.2x.
    html=html.replace("nearest(C,t,v=>v[0])+delta","nearest(C,t+delta/30,v=>v[0])")
    html=html.replace("e.event==='coin'","(e.event==='coin'||(e.event==='writer'&&!e.velocity))").replace(
        "z.event==='windup_cancel'","['windup_cancel','interrupted','launch_failed'].includes(z.event)").replace(
        "for(const s of attacks)","for(const s of attacks.concat(D.paths))").replace(
        "const names={hit:", "const names={lock:'標的確定',hostile_cycle:'敵攻撃周期',write_start:'書き込み開始',write_end:'書き込み終了',write_cancel:'書き込み中断',write:'文字確定',launch:'発射',launch_failed:'発射失敗',aim_cancel:'照準中断',attack_dp:'DP加算',attack:'攻撃開始',impact:'着弾',writer:'術弾',miss:'消失',interrupted:'中断',cancel:'麻痺中断',paralyze:'麻痺付与',hit:").replace(
        "a=locate(F[frame(Math.min(t,s.launch))],s.from)", "a=s.path?.length&&!pre?pos(s.path[0][1]):locate(F[frame(Math.min(t,s.launch))],s.from)").replace(
        "ball(a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q,5,col)",
        "const point=s.path?.findLast(row=>row[0]<=t);if(point)ball(...pos(point[1]),5,col);else ball(a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q,5,col)").replace(
        "'　着弾予定 '+fmt(s.end)","'　終了 '+(s.end>1e8?'未観測':fmt(s.end))")
    html=html.replace("start:e.t,launch,end,cancel:", "anim:e.anim,start:e.t,launch,end,cancel:").replace(
        "const who=v=>", "const motion=e=>e.anim==='Bounce'?'［跳躍・追尾］':e.anim==='Chain'?'［跳躍・補間］':e.anim==='Combat'?'［斬撃］':e.anim==='Attack'?'［投射］':'';const who=v=>").replace(
        "who(s.from)+' → '", "who(s.from)+motion(s)+' → '").replace(
        "const names={lock:'標的確定',hostile_cycle:'敵攻撃周期',write_start:", "const names={cage_heal:'檻の全快（仮説）',nerve_area:'神経損傷の範囲確定',chain_launch:'跳躍発射',chain_primary:'単体発動仮説',chain_release:'跳躍確定',chain_skip:'跳躍不成立',chain_impact:'跳躍着弾',chain_miss:'跳躍消失',soldier_entry:'操戈入場',absorb:'操戈吸収',nerve:'神経損傷',burst:'神経損傷爆発',lock:'標的確定',hostile_cycle:'敵攻撃周期',entry:'入場',entry_cancel:'入場中断',immune:'無敵で防止',ranking:'標的順位',skill_ready_attack:'攻撃解禁予定',expiry_cycle:'攻速復帰',steal_speed:'攻速奪取',pull:'引き寄せ',pulse_target:'パルス',first_bind:'初撃拘束',block:'ブロック',write_start:").replace(
        "![e.id,e.source,e.target].includes(selected)", "![e.id,e.source,e.target,...(Array.isArray(e.targets)?e.targets:[])].includes(selected)").replace(
        "names[e.event]+'　'", "names[e.event]+motion(e)+detail(e)+'　'").replace(
        "e.target!=null?' → '+who(e.target):''","e.target!=null?' → '+who(e.target):Array.isArray(e.targets)?' → '+e.targets.map(who).join('・'):''")
    html=html.replace("const motion=e=>", """const detail=e=>{
      if(e.event==='chain_release'||e.event==='chain_skip')return '［'+(e.queued!=null?'待機 '+((e.t-e.queued)*30).toFixed(1)+'F ':'')+(e.reason==='lost_pair'?'対象消失':e.reason==='no_pair'?'相手なし':'確定')+'］';
      if(e.event==='hit'&&e.burst_multiplier>1)return '［損傷爆発中 ×'+e.burst_multiplier+'　計算値 '+e.nominal+'　HP減少 '+e.amount+'］';
      if(e.event==='hit'&&e.nominal!=null&&e.nominal>e.amount)return '［計算値 '+e.nominal+'　HP減少 '+e.amount+'］';
      if(e.leg)return '［'+e.leg+'段目］';
      if(e.event==='hostile_cycle')return '［攻速 '+e.speed+'　前隙 '+((e.release-e.t)*30).toFixed(1)+'F　発生予定 '+fmt(e.release)+(e.animation_end!=null?'　終了予定 '+fmt(e.animation_end):'')+'］';
      if(e.event==='lock')return '［開始時 '+e.initial.map(who).join('・')+'］';
      if(e.event==='entry')return '［'+(e.phase==='change'?'変身 ':'')+e.frames+'F '+(e.gate?'通常攻撃待機':'')+(e.protected?' 無敵仮説':'')+'］';
      if(e.event==='cancel'&&e.next_attack!=null)return '［麻痺残り '+e.left+'　次回攻撃予定 '+fmt(e.next_attack)+'］';
      if(e.event==='paralyze')return '［+'+e.count+'　残り '+e.left+'　超過 '+e.excess+'］';
      if(e.event==='nerve')return '［+'+e.delta+'　累計 '+e.total+'］';
      if(e.event==='ranking'&&e.nerve_state)return '［'+e.candidates.map(([id,r])=>{
        const [amount,burst]=e.nerve_state[id];return '#'+id+' 残距離 '+r.toFixed(2)+(burst?' 爆発中':' 神経 '+amount)
      }).join(' / ')+'］';
      if(e.event==='ranking')return '［残距離 '+e.candidates.map(([id,r,b])=>'#'+id+' '+r.toFixed(3)+(b?' ブロック':'')).join(' / ')+'］';
      if(e.event==='skill_ready_attack')return '［'+fmt(e.ready)+'］';
      if(e.event==='expiry_cycle')return '［攻速 −'+e.lost+'　再攻撃 '+fmt(e.previous)+' → '+fmt(e.ready)+'］';
      if(e.event==='steal_speed')return '［攻速 +'+e.gained+'　累計 +'+e.speed+'　対象 −'+e.loss+'］';
      if(e.event==='pull')return '［引き寄せ　残距離差 '+e.delta.toFixed(3)+'　残り '+e.remaining.toFixed(3)+'］';
      if(e.event==='attack_dp'&&e.phase==='impact')return '［着弾時］';
      if(e.reason==='skill_end')return '［スキル終了］';
      return '';
    };const motion=e=>""")
    html=html.replace("...(Array.isArray(e.targets)",
                      "...(e.initial||[]),...(e.candidates||[]).map(c=>c[0]),...(Array.isArray(e.targets)")
    if mode.startswith(("3d","direct")) or mode=="release":
        html=height_view(html,mode)
    dest=panel.OUT/("g28_sync_"+Path(plan).stem+("_"+mode if mode.startswith(("3d","direct")) or mode=="release" else "")+".html")
    if local_output:
        dest=Path(local_output)
        if dest.suffix.lower()!=".html":raise ValueError("Expected .html destination")
    dest.parent.mkdir(parents=True,exist_ok=True)
    from impact_view import attach
    html=attach(html,data,film)
    if any(e["event"]=="entry" for e in data["log"]):
        html=html.replace("const attacks=", """const entries=log.filter(e=>['entry','entry_cancel','deploy'].includes(e.event));
const attacks=""").replace("  ctx.fillStyle=col;ctx.fillRect(x-33", """
  const born=entries.findLast(e=>e.name===n&&e.t<=t);
  if(born?.event==='entry'&&born.until>t){
    const left=Math.ceil((born.until-t)*30-1e-5);
    label((born.phase==='change'?'変身':born.gate?'入場':'無敵?')+left+'F',x,y-22,'#92edff',13,68)
  }
  ctx.fillStyle=col;ctx.fillRect(x-33""")
    if hp_observations:
        import hp_view
        html=hp_view.attach(html,data,film,hp_observations,mode)
    if mode.startswith("direct-") and film:
        import cancel_view
        html=cancel_view.attach(html,data,film)
        import nerve_view
        html=nerve_view.attach(html,data,film)
    if window is not None:
        data["window"]=window
        html=html.replace("D.film+'/'+c[1]+'.jpg'", "D.window.images[c[1]]").replace(
            "Math.abs(c[0]-t-delta/30)<.25","Math.abs(c[0]-t-delta/30)<.08").replace(
            "D.preset?173.6:0","D.window.focus").replace(
            "補正は停止中を除く録画フレーム単位。","録画8fps。補正はゲーム内1F単位。HPバーの消失は退場の推定。")
        html=html.replace("if(D.preset)for", """
for(const [s,t] of D.window.marks){
 const b=document.createElement('button');b.textContent=s+' '+fmt(t);b.onclick=()=>seek(frame(t));$('jumps').append(b)
}
if(D.preset)for""")
    payload=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    dest.write_text(html.replace("__PAYLOAD__",payload.replace("<",r"\u003c")),"utf8")
    print(dest,len(data["paths"]),len(clock),r["errors"][:1])

if __name__=="__main__":
    main(sys.argv[1],sys.argv[2],float(sys.argv[3]),*sys.argv[4:])

