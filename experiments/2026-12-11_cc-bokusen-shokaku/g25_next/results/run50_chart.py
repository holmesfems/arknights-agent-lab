"""Offline plot of one strict win. No timing or score is fed back to combat."""
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]))
from g25_run50.contact import assess, HERE
record=json.loads((HERE/"contact_results.json").read_text(encoding="utf8"))
rows=record["groups"]["replication"]["trials"]
wins=[r for r in rows if r["strict"]=="VICTORY"]
example=wins[0]
data=assess(example["seed"],detail=True)
assert all(data[k]==example[k] for k in ("strict","executed","finish","kills","life","remaining"))
svg=['<svg viewBox="0 0 1600 900" xmlns="http://www.w3.org/2000/svg" font-family="Yu Gothic, sans-serif"><rect width="1600" height="900" fill="#12223a"/>']
def label(x,y,t,size=28,c="#eff3fa"):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}">{t}</text>')
def line(x,y,x2,y2,c,w=1):
    svg.append(f'<path d="M{x} {y} L{x2} {y2}" stroke="{c}" stroke-width="{w}"/>')
def X(t):return 112+t*4.4
def Y(k):return 689-k*8.1
label(66,78,"13人・評価値870   ｜   Run 50 の撃破数",47)
label(70,137,f"全71操作を再現した例    seed {example['seed']}    10 Hz    残り耐久 1",28)
blue="#65e1d0"
gold="#ffd487"
label(1050,133,"● 実測",32,gold)
label(1270,133,"━ 予測",32,blue)
for k in (0,10,20,30,40,50,57):
    label(52,Y(k)+9,str(k),26)
    line(X(0),Y(k),X(320),Y(k),"#3b536d")
for t in range(0,301,50):
    label(X(t)-12,731,str(t),26)
label(1512,731,'秒',24)
t0=k=0
for e in data["timing"]:
    if e["event"]!="kill":continue
    t=e["t"]
    line(X(t0),Y(k),X(t),Y(k),blue,4)
    line(X(t),Y(k),X(t),Y(k+1),blue,4)
    k+=1
    t0=t
assert k==57
for t,x,p in data['compare']:
    svg.append(f'<circle cx="{X(t)}" cy="{Y(x[0])}" r="5" fill="{gold}"/>')
label(68,806,f"全操作での勝利は {len(wins)} / {len(rows)}。全勝利例で「兵」由来の操戈と「財」由来の追加魚が残存。",29)
label(68,858,"追加魚も撃破必須とすると全操作での勝利は0件。実機の勝率は未確定。",26,gold)
(D/'run50.svg').write_text('\n'.join(svg+['</svg>']),encoding="utf8")

