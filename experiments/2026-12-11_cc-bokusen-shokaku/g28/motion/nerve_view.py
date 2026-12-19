"""Independent recording and simulation markers. No influence on combat."""
import json
from pathlib import Path

def attach(html,data,film):
    if not data.get("clock"):return html
    obs=json.loads(Path(__file__).with_name("nerve_marks.json").read_text("utf8")).get(film)
    if not obs:return html
    clock={i:t for t,i,_ in data["clock"]}
    end=data["frames"][-1]["t"]
    marks=[]
    for k,label in [("upper","上段の紫光"),("lower","下段の稲妻")]:
        if not obs[k]:continue
        i=obs[k][1]
        if i in clock and clock[i]<=end:marks.append([clock[i],f"録画　{label} #{i}"])
    cage=json.loads(Path(__file__).with_name("cage_v2.json").read_text("utf8")).get(film)
    if cage:
        for _,i,on in cage["edges"]:
            if i in clock and clock[i]<=end:
                marks.append([clock[i],"録画　右檻付近の水色バー"+("出現" if on else "消失")+f" #{i}"])
        for e in data["log"]:
            if not cage["start"][0]<=e["t"]<=min(end,cage["end"][0]):continue
            kind=e["event"]
            if kind=="capture" and tuple(e["pos"])==(6,3):
                label="捕捉 "+", ".join("#"+str(i) for i in e["ids"])
            elif kind=="hit" and e.get("target")=="彷徨の檻@6,3":
                label=f"被弾　#{e['source']} から　残HP {e['hp']}"
            elif e.get("name")=="彷徨の檻@6,3" and kind in ("death","refresh"):
                label="消滅" if kind=="death" else "更新"
            else:continue
            marks.append([e["t"],"予測　右檻 "+label])
    soldiers=json.loads(Path(__file__).with_name("soldier_marks.json").read_text("utf8")).get(film)
    if soldiers:
        for point,label in zip(soldiers["edges"]+[soldiers["damage"]],
                               ("操戈付近のバー 2→1","操戈付近のバー 1→0","挟潮・来付近の表示 752")):
            if point and point[1] in clock and clock[point[1]]<=end:
                marks.append([clock[point[1]],f"録画　{label} #{point[1]}"])
        group={x["id"] for x in data["log"] if x["event"]=="spawn"
               and x.get("name")=="操戈" and tuple(x["pos"])==(9,2) and x["t"]<35}
        writers={x["id"] for x in data["log"] if x["event"]=="spawn" and x.get("name")=="挟潮・来"}
        for x in data["log"]:
            if x["t"]>min(35,end):continue
            if x["event"]=="soldier_entry" and x["id"] in group and x["until"]<=end:
                marks.append([x["until"],f"予測　操戈 #{x['id']} 移動解禁"])
            elif x["event"]=="absorb" and x["id"] in group:
                marks.append([x["t"],f"予測　操戈 #{x['id']} → #{x['target']} 強化"])
            elif x["event"]=="hit" and x.get("damage_display") and x["target"] in writers:
                marks.append([x["t"],f"予測　挟潮・来 #{x['target']} 被弾 {x['amount']:.2f}"])
    fish_frame=json.loads(Path(__file__).with_name("fish_marks.json").read_text("utf8")).get(film)
    if fish_frame in clock and clock[fish_frame]<=end:
        marks.append([clock[fish_frame],f"録画　浪裏玄跳付近の表示 980 #{fish_frame}"])
        fish={x["id"] for x in data["log"] if x["event"]=="spawn" and x["name"]=="浪裏玄跳"
              and tuple(x["pos"])==(5,5) and 100<x["t"]<107}
        for x in data["log"]:
            if x["t"]>min(end,110) or not isinstance(x.get("target"),int) or x["target"] not in fish:continue
            if x["event"]=="absorb":
                marks.append([x["t"],f"予測　操戈 #{x['id']} → 浪裏玄跳 #{x['target']} 強化"])
            elif x["event"]=="hit" and x.get("damage_display"):
                marks.append([x["t"],f"予測　浪裏玄跳 #{x['target']} 被弾 {x['amount']:.2f}"])
    flashes=json.loads(Path(__file__).with_name("escort_flashes.json").read_text("utf8")).get(film,[])
    for i,point in enumerate(flashes,1):
        if point and point[1] in clock and clock[point[1]]<=end:
            marks.append([clock[point[1]],f"録画　紫の発光 {i}　横 {point[2]:.1f}px #{point[1]}"])
    if not marks:return html
    for e in data["log"]:
        if not 105<=e["t"]<=min(117,end):continue
        if e["event"]=="burst":
            marks.append([e["t"],"予測　神経損傷爆発 #"+str(e["id"])])
        elif e["event"]=="impact" and e.get("name")=="トラゴーディア":
            marks.append([e["t"],"予測　トラゴーディア命中 #"+str(e["target"])])
    data["nerveMarks"]=sorted(marks,key=lambda row:row[0])
    bar="""<section class="bar"><b>操戈・神経損傷・檻</b>
<select id="nerveMark" aria-label="操戈・神経損傷・右檻の比較"></select>
<button id="jumpNerve">時刻に移動</button>
<small>録画の発光とバーは目印です。バーの消失だけでは檻の破壊を断定できません。</small></section>"""
    js="""
{
 const menu=$('nerveMark');
 D.nerveMarks.forEach(([t,label],i)=>menu.add(new Option(fmt(t)+'秒　'+label,i)));
 $('jumpNerve').onclick=()=>{delta=0;seek(frame(D.nerveMarks[Number(menu.value)||0][0]))};
 menu.onchange=$('jumpNerve').onclick;
}
"""
    return html.replace("</nav>","</nav>"+bar,1).replace("</script>",js+"</script>",1)

