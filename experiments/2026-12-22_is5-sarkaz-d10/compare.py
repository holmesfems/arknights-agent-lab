"""Build the local comparison page next to the captured JPEGs. No server or device."""
from __future__ import annotations

import json
from pathlib import Path

from review import read_runs


PAIRS = [
    (700, 770, "3層　敗退前と突破時", "左は耐久表示が5から4に下がった直後。右は装置を起動し、グムとブリキを配置。次の観測へ進むと左は敗北、右はSP49/50で停止。"),
    (533, 766, "3層　フェンの生存", "同じ初手でもR03は空き枠0、R05は1でフェンが既に再配置待ち。R05は妙想「理想」により総数も異なる。"),
    (247, 250, "5層　クレーンの置き直し", "どちらも撃破14。右隣の地上に向きを合わせた後、空き枠が1つ増え、ウィシャデルが手札に戻った。"),
    (605, 844, "5層　クレーンなしでの強制移動", "第1形態後の着地点を比較する。ボスの状態と防衛点の左、ウィシャデルを置く高台の空きを見る。"),
    (453, 848, "5層　ボスを倒した後", "R02は支援クレーン、R05は凛御シルバーアッシュ。次の観測まで撃破51を目標に進めた。"),
    (454, 849, "5層　撃破51の防衛線", "耐久表示、空き枠、敵の位置、スキルの状態を比較する。R05はS3を発動した後の観測。"),
    (815, 819, "5層　通常作戦からの立て直し", "左ではウィシャデルが再配置待ち。右はブリキを退却させ、ウィシャデルを同じ高台に戻してS3を使った後。"),
]


PAGE = """<!doctype html>
<html lang="ja">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';img-src 'self' file:;script-src 'unsafe-inline';style-src 'unsafe-inline';base-uri 'none'">
<title>戦闘の比較 ｜ サルカズの炉辺奇談</title>
<style>
*{box-sizing:border-box}body{margin:0;padding:2.2vw;background:#111918;color:#f0f4f2;
font:15px/1.65 system-ui,"Yu Gothic UI",sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1620px;margin:auto}h1{font-size:clamp(20px,2.2vw,30px);letter-spacing:.04em;margin:.35em 0}
h2,p{font-size:15px;margin:7px 0}header{margin-bottom:18px}
small{color:#bdc9c8;font-size:13px}strong{color:#8de8c8}button,input,select{font:inherit;color:inherit;accent-color:#88dec3}
select,button{max-width:100%;background:#253433;border:1px solid #56716e;border-radius:4px;min-height:42px;padding:6px 10px}
button:not(:disabled),select,a,input{cursor:pointer}button:disabled{opacity:.5}
section{display:grid;grid-template-columns:1fr 1fr;gap:18px}article{min-width:0;background:#1d2928;padding:12px;border-top:2px solid #8de8c8}
img{width:100%;display:block;background:#0c1111;aspect-ratio:16 / 9;color:#fff}
input,article select{width:100%;margin:0}nav{display:grid;grid-template-columns:auto 1fr auto;gap:10px;margin:12px 0 6px}
output{display:block;font-weight:650}code{color:#c3d7d6;overflow-wrap:anywhere}footer{margin-top:14px}
@media(max-width:840px){section{grid-template-columns:1fr}body{padding:12px}article{padding:9px}}
</style>
<main>
<header>
<strong>IS5　／　魂に直面 10</strong>
<h1>サルカズの炉辺奇談　戦闘の比較</h1>
<select aria-label="比較の起点" id="pair"></select>
<button type="button" id="reset">この比較の起点へ</button>
<p id="note" aria-live="polite"></p>
<small>バーの1目盛りは観測1件。実時間の間隔は一定ではありません。画像を選ぶと原寸で開きます。</small>
</header>
<section id="panels"></section>
<footer><small>時刻は日本時間。耐久はシールド込み。操作欄は指示した順序で、途中停止した場合には未実行の手順も含みます。盤面が見えなくなった観測は数値が空欄です。</small></footer>
</main>
<template id="panel"><article>
<select></select><h2></h2><a target="_blank" rel="noopener"><img alt=""></a>
<nav><button type="button" class="prev">前</button><input type="range" min="0" step="1"><button type="button" class="next">次</button></nav>
<output aria-live="polite"></output><small></small><p><code></code></p>
</article></template>
<script>
"use strict";
const {rows,pairs}=__DATA__;
const root=document.getElementById('panels');
const key=r=>r.run+'　'+r.stage;
const keys=[...new Set(rows.map(key))];
function panel(side){
  const box=document.getElementById('panel').content.firstElementChild.cloneNode(true);
  root.append(box);
  const el=s=>box.querySelector(s), menu=el('select'), slider=el('input');
  menu.setAttribute('aria-label',side+'の戦闘');
  slider.setAttribute('aria-label',side+'の観測');
  for(const group of keys)menu.add(new Option(group,group));
  let series=[];
  function show(index){
    const r=series[index];
    slider.value=String(index);
    el('.prev').disabled=index===0;
    el('.next').disabled=index===series.length-1;
    const heading=key(r)+'　#'+r.id+'　'+(index+1)+' / '+series.length;
    el('h2').textContent=heading;
    const src=r.id.padStart(4,'0')+'.jpg';
    el('a').href=src;
    el('img').alt=heading;
    el('img').src=src;
    el('output').textContent='撃破 '+(r.k||'–')+'/'+(r.total||'–')+'　耐久 '+(r.life||'–')+'　空き '+(r.free||'–')+'　DP '+(r.dp||'–');
    el('small').textContent=r.observed_jst+'　'+(r.speed||'—')+'　'+(r.check==='timeout'?'時間上限':r.check?'要確認':'');
    el('code').textContent=r.plan;
  }
  function select(group,index=0){
    menu.value=group;
    series=rows.filter(r=>key(r)===group);
    slider.max=String(series.length-1);
    show(index);
  }
  menu.onchange=()=>select(menu.value);
  slider.oninput=()=>show(slider.valueAsNumber);
  el('.prev').onclick=()=>show(slider.valueAsNumber-1);
  el('.next').onclick=()=>show(slider.valueAsNumber+1);
  return id=>{
    const row=rows.find(r=>Number(r.id)===id);
    const group=key(row);
    select(group,rows.filter(r=>key(r)===group).indexOf(row));
  };
}
const left=panel('左'),right=panel('右'),choice=document.getElementById('pair');
pairs.forEach((p,i)=>choice.add(new Option(p[2],String(i))));
function jump(){
  const [a,b,,note]=pairs[Number(choice.value)];
  left(a);right(b);
  document.getElementById('note').textContent='起点の見どころ　'+note;
}
choice.onchange=jump;
document.getElementById('reset').onclick=jump;
jump();
</script>
</html>
"""


def build(folder: Path) -> Path:
    _, rows = read_runs()
    ids = {int(row["id"]) for row in rows}
    if any(a not in ids or b not in ids for a, b, _, _ in PAIRS):
        raise ValueError("comparison refers to a missing observation")
    absent = [i for i in sorted(ids) if not (folder / f"{i:04d}.jpg").is_file()]
    if absent:
        raise FileNotFoundError(f"{len(absent)} images missing from {folder}, first id {absent[0]}")
    data = json.dumps({"rows": rows, "pairs": PAIRS}, ensure_ascii=False)
    output = folder / "index.html"
    output.write_text(PAGE.replace("__DATA__", data.replace("<", r"\u003c")), encoding="utf-8")
    return output


if __name__ == "__main__":
    print(build(Path(__file__).resolve().parents[2] / "tmp" / "is5-20261222"))
