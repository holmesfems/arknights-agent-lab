"""Compare red markers and simulated attack cancellations without pairing ambiguous events."""
import json
from pathlib import Path

def attach(html,data,film):
    rows=json.loads(Path(__file__).with_name("cancel_marks.json").read_text("utf8"))
    if film not in rows or not data.get("clock"):return html
    obs=rows[film]
    clock={i:t for t,i,_ in data["clock"]}
    end=data["frames"][-1]["t"]
    times=[]
    for g in obs["marks"]:
        t=clock.get(g["frame"])
        if t is not None and t<=end:
            times.append([t,"録画　赤い数字"+("（重複候補）" if not obs["clear"] else "")])
    if not times:return html
    lo,hi=obs["window"]
    for e in data["log"]:
        if not lo<=e["t"]<=min(hi,end):continue
        if e["event"]=="cancel":
            times.append([e["t"],"予測　麻痺中断 #"+str(e["id"])])
        if e["event"]=="kill":
            times.append([e["t"],"予測　撃破 #"+str(e["id"])])
    data["cancelMarks"]=sorted(times)
    bar="""<section class="bar"><b>麻痺と撃破</b>
<select id="cancelMark" aria-label="録画の表示と予測イベント"></select>
<button id="jumpCancel">時刻に移動</button>
<small>赤い数字はダメージ表示の候補。発生源と標的は未確定。</small></section>"""
    js="""
{
 const menu=$('cancelMark');
 D.cancelMarks.forEach(([t,label],i)=>menu.add(new Option(fmt(t)+'秒　'+label,i)));
 $('jumpCancel').onclick=()=>{delta=0;seek(frame(D.cancelMarks[Number(menu.value)||0][0]))};
 menu.onchange=$('jumpCancel').onclick;
}
"""
    return html.replace("</nav>","</nav>"+bar,1).replace("</script>",js+"</script>",1)

