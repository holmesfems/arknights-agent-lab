"""Post-lock presentation only. Do not invoke the simulator or inspect source logs."""
from pathlib import Path
import json
import html
from hashlib import sha256

D=Path(__file__).resolve().parent
P=D.parents[1]/'g25_results'
def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def f(x):
    return '—' if x is None else f'{x:.3f}'
def scores(m):
    return '|'.join(f(m[k]) for k in ('kill_mae','dp_mae','slots'))
lines=['# 追加検証の数表','', '左の3列が点平均、右の3列が試行平均。枠は一致率。通常は最初の不成立より前の観測だけを使うため比較対象の点数が異なる。全点は診断値。','']
bars=[]
for key,title in [('development','開発'),('validation','検証'),('secondary','追加の未知群')]:
    r=read(D/(key+'_new.json'))
    old=read((D if key=='secondary' else P)/(key+'_old.json'))
    lines+=['## '+title,'','|予測|区間開始|点|撃破|DP|枠|撃破|DP|枠|','|---|---|---:|---:|---:|---:|---:|---:|---:|']
    models=[('旧',old,'battle'),('追試',r,'battle'),('中央値',r,'median'),('近傍',r,'neighbor'),('平均',r,'mean'),('旧通常',old,'strict_prefix'),('追試通常',r,'strict_prefix')]
    for label,model,k in models:
        for t,m in model['metrics'][k].items():
            lines.append(f"|{label}|{t}|{m['micro']['n']}|{scores(m['micro'])}|{scores(m['macro'])}|")
    lines+=['','|予測|順位正解|有差ペア|同点含む照合数|','|---|---:|---:|---:|']
    for label,model,k in models:
        v=model['ranking'][k]
        lines.append(f"|{label}|{f(v['mean'])}|{v['n']}|{len(v['votes'])}|")
    lines+=['','|試行|撃破旧|追試|中央値|近傍|DP追試|枠追試|通常|','|---|---:|---:|---:|---:|---:|---:|---|']
    for trial,v in r['trials'].items():
        m=r['metrics']['battle']['all']['by'][trial]
        values=[f(row['metrics'][k]['all']['by'][trial]['kill_mae']) for _,row,k in models[:4]]
        lines.append('|'+trial+'|'+'|'.join(values)+f"|{f(m['dp_mae'])}|{f(m['slots'])}|{v['strict_outcome']}|")
    lines+=['']
    bars.append((title,[(label,model['metrics'][k]['all']['micro']['kill_mae']) for label,model,k in models[:4]]))
lines+=['## 開発5試行の感度','', '撤退なし・ありは99.7秒のイネス生存。侵入MAEは2試行。','',
        '|条件|撃破|DP|枠|終盤枠|侵入秒|撤退なし|あり|','|---|---:|---:|---:|---:|---:|---|---|']
for k,v in read(D/'study.json').items():
    lines.append(f"|{k}|{scores(v['all'])}|{f(v['late']['slots'])}|{f(v['film']['leak_mae']['mean'])}|{v['center']['omit']}|{v['center']['reset']}|")
(D/'tables.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" font-family="Yu Gothic, sans-serif"><rect width="1600" height="900" fill="#132239"/>']
def txt(x,y,t,size,color='#f4f7fc'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(t)}</text>')
txt(70,85,'撃破数の予測誤差   ｜   870・追加検証',48)
txt(70,144,'全観測点の平均絶対誤差（体）    短いほど良い',30,'#b6c9de')
for j,(label,rows) in enumerate(bars):
    x=70+j*510
    txt(x,240,label+['   346点','   499点','   360点'][j],34)
    for i,(n,v) in enumerate(rows):
        y=307+105*i
        txt(x,y,n+'    '+f(v),28)
        fill=['#829ec8','#63e2c6','#e5c88b','#bba5ef'][i]
        svg.append(f'<rect x="{x}" y="{y+14}" width="{v*590}" height="26" rx="5" fill="{fill}"/>')
txt(70,774,'未知群は10試行中9試行が同系統。通常モードで入力列が成立したのは4試行。',30)
txt(70,832,'操作不成立後を含む診断値。未知群の優劣を比較できるペアは0件。',30,'#e5c88b')
(D/'comparison.svg').write_text('\n'.join(svg+['</svg>']),encoding='utf8')

