"""Export a standalone analytical replay. No assets, network, or live inputs."""
import json
from pathlib import Path

from lab_routes import DATA


def write(result, path):
    if not result.get("frames"):
        raise ValueError("viewer requires at least one sampled frame")
    data = {k: result.get(k) for k in ("frames", "valid", "diagnostic", "status")}
    data["log"] = list(result.get("log", []))
    data["log"].extend(dict(e, event=e["op"]) for e in result.get("stage_events", []))
    data["log"].extend(dict(e, event="error") for e in result.get("errors", []))
    data["tiles"] = [r[:4] for r in DATA["tiles"]]
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    # Untrusted operator names must remain text inside this script element.
    Path(path).write_text(HTML.replace("__DATA__", payload.replace("<", "\\u003c")), encoding="utf8")


HTML = r"""<!doctype html>
<html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>墨染めの書閣 | 戦闘予測</title>
<style>
*{box-sizing:border-box}
body{background:#070f18;color:#e6eef5;margin:0;display:grid;min-height:100vh;place-items:center;
font:clamp(12px,1.2vw,20px) "Yu Gothic UI",sans-serif}
main{width:min(100vw,158vh);background:#0b1521}
canvas{display:block;width:100%;aspect-ratio:16/9}
nav{display:flex;align-items:center;gap:.6em;padding:.75em;background:#162535}
button,select{font:inherit;border:1px solid #496074;border-radius:.32em;background:#1a3043;color:inherit;padding:.34em .7em}
button{cursor:pointer}button:hover{background:#26516b}button:focus-visible,select:focus-visible{outline:2px solid #70fce5}
#seek{flex:1;min-width:20px;accent-color:#70fce5}
output{font-variant-numeric:tabular-nums} @media(max-width:640px){output{display:none}}
</style>
<main>
<canvas width="1600" height="900" aria-label="戦闘予測。左に盤面、右に味方の状態とイベント、下に撃破数の推移。敵を選ぶと個体のHPを追跡。"></canvas>
<nav><button id="play">▶ 再生</button><button id="back" aria-label="前の標本">◀</button>
<button id="next" aria-label="次の標本">▶</button>
<input id="seek" type="range" min="0" step="1" value="0" aria-label="戦闘時刻">
<output id="readout"></output>
<select id="rate" aria-label="再生速度"><option value=".25">¼×</option><option value=".5">½×</option>
<option selected value="1">1×</option><option value="2">2×</option><option value="4">4×</option></select>
<button id="full">全画面</button></nav></main>
<script>
"use strict";
const data=__DATA__, F=data.frames, last=F.length-1;
const $=s=>document.querySelector(s), canvas=$("canvas"), c=canvas.getContext("2d");
const teal="#67ecda",warm="#ff886e",gold="#ffd583",pale="#e4eef7",dim="#9eb4c9",dark="#0b1521";
const log=(data.log||[]).slice().sort((a,b)=>a.t-b.t);
const labels={skill:"スキル",deploy:"配置",death:"戦闘不能",kill:"撃破",retreat:"撤退",burst:"神経爆発",
 leak:"侵入",stamp:"印字",dive:"潜行",surface:"浮上",block:"ブロック",device:"装置",expire:"終了",
 wall:"山出現",extract:"抽出",cancel:"麻痺",error:"操作不成立",steal:"文字回収"};
const signs={Fortune:"財",Camp:"兵",Highland:"山",Knife:"刀",Fish:"魚",Empty:"□"};
const board=([x,y])=>[103+x*93,234+y*93];
const clamp=(n,a,b)=>Math.max(a,Math.min(n,b));
function text(s,x,y,color=pale,size=19,align="left",width=1600,bold=false){
 c.fillStyle=color;c.font=(bold?"700 ":"500 ")+size+'px "Yu Gothic UI","Meiryo",sans-serif';
 c.textAlign=align;c.textBaseline="middle";c.fillText(String(s),x,y,width);
}
function box(x,y,w,h,color){c.fillStyle=color;c.fillRect(x,y,w,h)}
function line(a,b,color,w=2){
 c.strokeStyle=color;c.lineWidth=w;c.beginPath();c.moveTo(...a);c.lineTo(...b);c.stroke();
}
function dot(x,y,r,color){c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill()}
function hp(u,x,y,w,color){
 box(x,y,w,5,"#314356");box(x,y,w*clamp(u.hp/(u.max_hp||1),0,1),5,color);
}
function header(f){
 box(0,0,1600,900,dark);box(0,0,9,79,teal);
 text("墨染めの書閣",40,41,pale,34,"left",280,true);
 text("870   /   戦闘予測",305,42,dim,21);
 const flagged=data.diagnostic||!data.valid;
 text(data.diagnostic?"診断用・採点対象外":data.valid?"シミュレーション":"評価対象外",530,42,flagged?gold:teal,20);
 for(const [i,[k,v]] of [["戦闘秒",f.t.toFixed(2)],["撃破",f.kills+" / 57"],["耐久",f.life],["DP",f.dp],["残枠",f.slots]].entries()){
   const x=848+i*151;text(k,x,20,dim,16,"center");
   text(v,x,53,(i===2&&v<=0)?warm:pale,28,"center",136,true);
 }
 line([38,80],[1562,80],"#243748");
}
function field(f){
 const stage=f.stage||{}, unitPos=new Map();
 for(let i=0;i<11;i++)text(i,103+i*93,96,dim,15,"center");
 for(let j=-1;j<=5;j++)text(j,29,234+j*93,dim,15,"center");
 for(const [i,j,k,t] of data.tiles){
  const [x,y]=board([i,j]);
  box(x-45,y-45,90,90,t==="RANGED"?"#2a4156":t==="MELEE"?"#172d3c":"#121f2d");
  if(k==="character"){c.strokeStyle="#8c784e";c.lineWidth=1;c.strokeRect(x-41,y-41,82,82)}
  const sign={start:"出現",flystart:"飛行",end:"防衛",hole:"穴",telin:"転入",telout:"転出"}[k];
  if(sign){let col=k==="end"?"#6cbfff":k.endsWith("start")?warm:dim;
   text(sign,x,y-30,col,15,"center");box(x-45,y+41,90,4,col)}
 }
 for(const [i,j,g] of stage.glyphs||[]){
  const [x,y]=board([i,j]);text(signs[g]||g,x-27,y-27,g==="Empty"?"#6e7375":gold,22,"center",30);
 }
 for(const p of stage.walls||[]){const [x,y]=board(p);text("山",x,y,gold,38,"center")}
 for(const p of f.stones||[]){const [x,y]=board(p);dot(x+27,y+24,10,pale);dot(x+27,y+24,6,dark)}
 for(const p of f.drones||[]){const [x,y]=board(p);text("機",x,y,teal,20,"center")}
 const short={"指揮センター":"指揮","マントラ":"マントラ","トラゴーディア":"トラゴ","クロージャ":"クロ","ミュルジス":"ミュル","凛御シルバーアッシュ":"凛御","バグパイプ":"バグ","マゼラン":"マゼ","スズラン":"スズ"};
 for(const [name,u] of Object.entries(f.units)){
  const [x,y]=board(u.pos),color=u.active?gold:teal; unitPos.set(name,[x,y]);
  box(x-38,y-14,76,36,color);text(short[name]??(name.includes("彷徨")?"檻":name.slice(0,4)),x,y+4,dark,19,"center",70,true);
  hp(u,x-38,y+26,76,color);
 }
 const placed=[];
 for(const [id,e] of Object.entries(f.enemies)){
  if(!e.pos||(e.hidden&&e.swimming===false))continue;
  let [x,y]=board(e.pos);
  const ox=x,oy=y;
  const busy=(a,b)=>placed.some(([j,k])=>Math.hypot(a-j,b-k)<41)||
    [...unitPos].some(([key,[j,k]])=>typeof key==="string"&&Math.abs(a-j)<58&&Math.abs(b-k-5)<47);
  const offsets=[[0,0],[0,-23],[-22,-24],[22,-24],[0,-44],[-44,0],[44,0],[0,44],[-42,-42],[42,-42],[-42,42],[42,42],[0,-74]];
  for(const [dx,dy] of offsets){
   if(oy+dy>115&&oy+dy<710&&!busy(ox+dx,oy+dy)){x=ox+dx;y=oy+dy;break}
  }
  if(x!==ox||y!==oy)line([ox,oy],[x,y],dim,2);
  placed.push([x,y]);
  unitPos.set(Number(id),[x,y]);
  const col=e.hidden?"#b496db":warm;
  if(Number(id)===selected)dot(x,y,22,gold);
  dot(x,y,19,dark);dot(x,y,16,col);if(e.hidden)dot(x,y,13,dark);
  text(id,x,y,e.hidden?col:dark,16,"center",28,true);hp(e,x-17,y+19,34,col);
 }
 return unitPos;
}
function side(f,positions){
 box(1111,100,454,655,"#112130");
 text("配置中",1137,128,pale,23,"left",125,true);
 text("HP",1392,128,dim,17,"right");text("SP",1515,128,dim,17,"right");
 const entries=Object.entries(f.units);
 const step=Math.min(43,350/Math.max(1,entries.length));
 entries.forEach(([n,u],i)=>{
  const y=169+i*step,col=u.active?gold:teal;
  text(n,1137,y,col,Math.min(19,step*.6),"left",185,true);
  text(Math.ceil(u.hp),1392,y,pale,17,"right");hp(u,1405,y-2,61,col);
  text(u.active?"発動":u.need?Math.floor(u.sp||0)+"/"+u.need:"–",1544,y,col,16,"right");
 });
 line([1137,529],[1535,529],"#365066");
 text("直近のイベント",1137,555,pale,20,"left",310,true);
 let rows=0;
 for(let i=log.length-1;i>=0;i--){
  const e=log[i],age=f.t-e.t;
  if(age<0)continue;
  if(age>.45&&rows>=5)break;
  if(e.event==="hit"&&age<.45){
   const a=positions.get(e.source),b=positions.get(e.target);
   if(a&&b){
    const col=typeof e.source==="number"?warm:teal;
    c.globalAlpha=1-age/.45;line(a,[b[0],b[1]-17],col,2);dot(b[0],b[1]-17,3,col);
    text(Math.round(e.amount||0),b[0]+10,b[1]-31-age*34,pale,17,"left",80,true);c.globalAlpha=1;
   }
  }
  if(rows<5&&Object.hasOwn(labels,e.event)){
   const y=592+rows*33;
   text(e.t.toFixed(2),1137,y,dim,17);text(labels[e.event],1219,y,e.event==="skill"?gold:teal,17);
   const who=e.name??e.value??e.action?.name??e.action?.value??"";
   text((e.id!=null?"#"+e.id+"  ":"")+who,1327,y,pale,17,"left",207);rows++;
  }
 }
}
function timeline(f){
 text("■ 味方",59,760,teal,18);text("■ スキル中",176,760,gold,18);
 text("● 敵 ID",336,760,warm,18);text("○ 潜行",456,760,"#b496db",18);
 const enemy=f.enemies[selected];
 const detail=selected==null?"線は直近の命中　・　敵を選ぶと HP を追跡":
  "#"+selected+"   "+(enemy?enemy.name+"   HP "+Math.ceil(enemy.hp)+" / "+Math.ceil(enemy.max_hp)
     +"   神経 "+Math.round(enemy.nerve||0)+"   麻痺 "+(enemy.paralysis||0):"盤面外");
 text(detail,1078,760,selected==null?dim:gold,17,"right",500);
 box(38,777,1527,100,"#112130");
 text("撃破数",65,804,pale,18);text("推移",65,840,dim,16);
 const max=F.reduce((m,p)=>Math.max(m,p.kills),1);
 const at=p=>166+1359*(p.t-F[0].t)/Math.max(.001,F[last].t-F[0].t);
 let prev=[166,850];
 for(const p of F){
  const q=[at(p),850-54*p.kills/max];line(prev,q,p.t<=f.t?teal:"#446073",3);prev=q;
 }
 line([at(f),786],[at(f),854],gold);text(F[0].t+" s",166,864,dim,14);text(F[last].t+" s",1525,864,dim,14,"right");
}
let current=-1,playing=false,start=0,offset=0,selected=null,points,raf;
canvas.onclick=e=>{
 const rect=canvas.getBoundingClientRect();
 const x=(e.clientX-rect.left)*1600/rect.width,y=(e.clientY-rect.top)*900/rect.height;
 const pick=[...points].reverse().find(([id,[a,b]])=>typeof id==="number"&&Math.hypot(x-a,y-b)<=22);
 selected=pick&&pick[0]!==selected?pick[0]:null;
 const i=current;current=-1;show(i);
};
function show(i){
 i=clamp(i,0,last);if(current===i)return;current=i;
 const f=F[i];header(f);points=field(f);side(f,points);timeline(f);
 $("#readout").textContent=f.t.toFixed(2)+" / "+F[last].t.toFixed(2)+" s";$("#seek").value=i;
}
function pause(){playing=false;cancelAnimationFrame(raf);$("#play").textContent="▶ 再生"}
function clock(){
 if(!playing)return;
 const target=offset+(performance.now()-start)/1000*Number($("#rate").value);
 let i=current;while(i<last&&F[i+1].t<=target)i++;show(i);
 if(i===last)pause();else raf=requestAnimationFrame(clock);
}
function reset(){start=performance.now();offset=F[current].t}
function toggle(){
 if(playing){pause();return}
 if(current===last)show(0);reset();playing=true;$("#play").textContent="Ⅱ 停止";clock();
}
function seek(i){pause();show(i)}
$("#seek").max=last;$("#seek").oninput=e=>seek(Number(e.target.value));
$("#back").onclick=()=>seek(current-1);$("#next").onclick=()=>seek(current+1);
$("#play").onclick=toggle;$("#rate").onchange=reset;
$("#full").onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
document.addEventListener("keydown",e=>{
 if(["BUTTON","SELECT","INPUT"].includes(e.target.tagName))return;
 if(e.code==="Space"){e.preventDefault();toggle()}
 if(e.code==="ArrowLeft")seek(current-1);
 if(e.code==="ArrowRight")seek(current+1);
});
function fromHash(){
 const t=Number((globalThis.location?.hash||"").slice(1));
 const i=F.findIndex(f=>f.t>=t);
 show(i<0?last:i);
}
globalThis.onhashchange=()=>{pause();fromHash()};
fromHash();
</script></html>"""
