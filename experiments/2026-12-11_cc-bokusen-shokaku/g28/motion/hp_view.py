"""Optional HUD observations. This module runs after battle simulation."""
import json
from pathlib import Path

def attach(html,data,film,path,mode):
    row=json.loads(Path(path).read_text("utf8"))[film]
    clock={i:t for t,i,_ in data["clock"]}
    if any(i not in clock or abs(clock[i]-t)>.001 for t,i,_ in row["marks"]):
        raise ValueError("HP marks from a different clock")
    data["hpBars"]={str(i):bars for t,i,bars in row["samples"] if i in clock}
    data["hpTimes"]=[x[0] for x in row["marks"]]
    panel="""<section class="bar"><label><input type="checkbox" id="showHP" checked>実機HP幅</label>
<button id="hp1">2本目の出現</button><button id="hp2">3本目の出現</button>
<small id="hpText"></small></section>"""
    js="""
 for(const [j,at] of D.hpTimes.entries()) {
   const btn=$('hp'+(j+1));
   btn.textContent+=' '+fmt(at)+'秒';
   btn.onclick=()=>{delta=0;seek(frame(at))};
 }
"""
    draw="""
  const bars=ok?D.hpBars[c[1]]:null;
  $('hpText').textContent=bars?.length?'上から '+bars.map(b=>b[2]+'px').join(' / ')+'　橙色の連続幅。遮蔽で欠測あり':'HP幅の観測なし';
  if(bars&&$('showHP').checked){
    ov.save();
    for(const [x,y,w,h] of bars){
      const a=x*.6,b=y*.6;
      ov.strokeStyle='#fff';ov.lineWidth=1;ov.strokeRect(a-1,b-1,w*.6+2,h*.6+2);
      ov.fillStyle='#071526e8';ov.fillRect(a-37,b-5,34,14);
      ov.fillStyle='#fff';ov.font='bold 11px sans-serif';ov.textAlign='right';ov.fillText(w+'px',a-5,b+6);
    }
    ov.restore();
  }
"""
    if "  $('stamp').textContent=" not in html:raise ValueError("missing overlay")
    return html.replace("</nav>","</nav>"+panel,1).replace("  $('stamp').textContent=",draw+"  $('stamp').textContent=",1).replace(
        "</script>",js+" $('showHP').onchange=draw;\n</script>",1)

