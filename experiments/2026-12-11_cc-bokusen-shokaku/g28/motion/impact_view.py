"""Optional video labels for R7 HTML export. No data enters combat."""
from pathlib import Path
import json


def attach(html,data,film):
    if not film or not data["clock"]:return html
    labels=json.loads(Path(__file__).with_name("closure_impacts.json").read_text("utf8"))
    clock={i:t for t,i,_ in data["clock"]}
    end=data["frames"][-1]["t"]
    marks=[]
    used=set()
    for i,a,b,kind in labels["films"].get(film,[]):
        if i not in clock or clock[i]>end:continue
        t=clock[i]
        interval=None
        if a is not None and i+a in clock and i+b in clock and clock[i+b]<=end:
            interval=[clock[i+a],clock[i+b]]
        shots=[s for s in data["paths"] if s["from"]=="クロージャ" and s.get("path")
               and s["launch"] not in used and abs(s["launch"]-t)<.5]
        shot=min(shots,key=lambda s:abs(s["launch"]-t),default=None)
        at=hit=target=None
        if shot:
            at=shot["launch"]
            target=shot["to"]
            used.add(at)
            if shot.get("outcome")=="impact":hit=shot["end"]
        marks.append(dict(t=t,image=i,interval=interval,kind=kind,at=at,hit=hit,target=target))
    if not marks:return html
    data["marks"]=marks
    bar="""<section class="bar"><b>クロージャ　録画照合</b>
<select id="marker" aria-label="発射コマ"></select>
<button id="releaseMark">実機 発射</button><button id="impactMark">実機 着弾候補</button>
<button id="simLaunch">予測 発射</button><button id="simHit">予測 着弾</button>
<small id="residual"></small></section>"""
    js="""
{
 const menu=$('marker');
 D.marks.forEach((m,j)=>menu.add(new Option(fmt(m.t)+'秒　画像'+m.image,j)));
 const change=()=>{
   const m=D.marks[Number(menu.value)||0], range=m.interval;
   const bind=(id,t)=>{
     $(id).disabled=t==null;
     $(id).onclick=t==null?null:()=>{delta=0;seek(frame(t))};
   };
   bind('releaseMark',m.t);bind('impactMark',range?.[0]);
   bind('simLaunch',m.at);bind('simHit',m.hit);
   const diff=(a,b)=>a==null?'未対応':((a-b)*30).toFixed(1)+'F';
   const err=(a,b)=>range&&a!=null?
     (range[0]===range[1]?diff(a,range[0]-b):
      diff(a,range[1]-b)+'〜'+diff(a,range[0]-b)):'判定不可';
   $('residual').textContent='予測 − 実機（補正0F）　発射 '+diff(m.at,m.t)+
     '　着弾 '+err(m.hit,0)+'　飛行時間 '+err(m.hit==null?null:m.hit-m.at,m.t)+
     '　予測標的 '+(m.target??'不明')+'　'+
     ({spark:'粒子',red:'赤い発光',overlap:'他の光と重複',masked:'遮蔽'})[m.kind]+
     (range?'　候補 '+fmt(range[0])+'〜'+fmt(range[1])+'秒':'');
 };
 menu.onchange=()=>{change();$('releaseMark').onclick()};
 change();
}
"""
    return html.replace("</nav>","</nav>"+bar,1).replace("</script>",js+"</script>",1)

