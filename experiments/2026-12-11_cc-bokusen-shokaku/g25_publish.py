"""Render tables and silent chart from frozen results. No prediction calls."""
from g25_eval import OUT,read
from g25_freeze import verify
from html import escape

verify()
def n(x):
    return "—" if x is None else f"{x:.3f}"

def line(*values):
    page.append("|"+"|".join(map(str,values))+"|")

def header(*labels):
    line(*labels)
    line(*(["---"]*len(labels)))

page=["# 全観測点と試行等重みの比較","","各欄は撃破MAE / DP MAE / 残枠一致率（0〜1）。区間は左端を含み右端を含まない。左列は全点平均、右列は区間に観測のある試行ごとの平均。通常前半は操作エラーより前に通常計算が返した範囲だけで、他と母数が違う。旧・新は全点診断。ペアは各区間別ではなく最終共通時点のみ。",""]
def show(v):
    return " / ".join(n(v[k]) for k in ("kill_mae","dp_mae","slots"))

for tag,title in [("development","開発"),("validation","検証"),("holdout","最終")]:
    old,new=[read(OUT/f"{tag}_{v}.json") for v in ("old","new")]
    page+=["## "+title,""]
    header("帯","方式","点","試行","全点","試行平均","ペア正解/有差")
    for b in ("all","0","30","60","100","140"):
        for label,k,d in [("旧","battle",old),("新","battle",new),("中央値","median",new),("近傍","neighbor",new),("平均","mean",new),("通常前半","strict_prefix",new)]:
            v=d["metrics"][k][b]
            p=d["ranking"][k]
            score=str(sum(x['correct'] or 0 for x in p['votes']))+"/"+str(p['n']) if b=="all" else ""
            line(b,label,v["micro"]["n"],v["trials"],show(v["micro"]),show(v["macro"]),score)
    page+=["","### "+title+"の試行別結果",""]
    header("試行","点","旧","新","中央値","近傍","入力末尾または観測末尾","通常結果","最初のエラー")
    for k,v in new["trials"].items():
        err=v["first_error"]
        line(k,new['metrics']['battle']['all']['by'][k]['n'],*[show(r['metrics'][m]['all']['by'][k]) for r,m in [(old,"battle"),(new,"battle"),(new,"median"),(new,"neighbor")]],v["end"],v["strict_outcome"],str(err[0]["t"])+" "+err[0]["reason"] if err else "—")
    page+=[""]
page+=["## 開発用の一条件変更","","defaultとの差を読む。センター列は撤退あり／なしの99.7秒でのイネス在場。侵入は既報時計での2試行。",""]
header("仮説","全点","140秒以降","撃破秒","侵入秒","センター")
for k,v in read(OUT/"study.json").items():
    line(k,show(v["all"]),show(v["late"]),n(v['film']['event_mae']['mean']),n(v['film']['leak_mae']['mean']),str(int(v['center']['reset']))+"/"+str(int(v['center']['omit'])))
(OUT/"tables.md").write_text("\n".join(page)+"\n",encoding="utf8")

ink="#edf5fa"
amber="#f4b25e"
mint="#43dfc2"
soft="#a8bdce"
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" width="1600" height="900"><rect width="1600" height="900" fill="#0b1927"/><g font-family="Yu Gothic, sans-serif">']
def label(x,y,s,size=26,color=ink):
    svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}">{escape(str(s))}</text>')
def rect(x,y,w,h,c):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" rx="4"/>')
label(78,78,"墨染めの書閣   /   870      +      GOAL 2.5      /      未知 4 試行・231 点",26,mint)
label(76,160,"撃破数の誤差は半減に近づいた。過去の中央値には届かない。",46)
label(80,236,"撃破数の平均絶対誤差（体）    小さいほど良い",25,soft)
for j,(name,d,m,c) in enumerate([("Goal 2",old,"battle",amber),("Goal 2.5",new,"battle",mint),("類似記録",new,"neighbor",soft),("過去の中央値",new,"median",soft)]):
    value=d["metrics"][m]["all"]["micro"]["kill_mae"]
    y=282+j*90
    label(80,y+33,name,31)
    rect(345,y,1020,42,"#203448")
    rect(345,y,2550*value,42,c)
    label(1390,y+33,n(value),35,c)
rect(80,677,1440,2,"#355366")
label(80,750,"通常評価で全操作が成立したのは 1 / 4 試行",37,amber)
label(80,814,"棒は不成立後も続けた診断値。最終共通時点の撃破数は全6組が実測同数で、順位を判定できない。",25,soft)
svg.append("</g></svg>")
(OUT/"holdout.svg").write_text("\n".join(svg),encoding="utf8")
