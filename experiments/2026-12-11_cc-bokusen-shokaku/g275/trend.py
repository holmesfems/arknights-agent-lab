"""Two separate scales, diagnostic data only."""
from pathlib import Path
import json
out=Path(__file__).resolve().parent
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900"><rect width="1600" height="900" fill="#102034"/><g font-family="Yu Gothic UI, sans-serif" fill="#eff5fb">']
def label(x,y,s,size,color='#eff5fb'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{s}</text>')
label(80,81,'墨染めの書閣    /    870     +     GOAL 2.75',26,'#7edbd1')
label(80,167,'撃破数が合っても、侵入時刻はずれる',56)
label(345,256,'撃破数の平均絶対誤差   346点・体',29)
label(965,256,'初侵入の平均絶対誤差   2試行・秒',29)
for i,(key,name) in enumerate([('G2','Goal 2'),('A','Goal 2.5   A'),('B','人間判定   B'),('C','開封前   C'),('plus','書字   C+'),('Q','最新   Q')]):
    if i:
        d=json.loads((out/f'eval/{key}_development.json').read_text(encoding='utf8'))
        vals=d['metrics']['battle']['all']['micro']['kill_mae'],d['video']['leak_mae']['mean']
    else:vals=.419,7.025
    y=331+76*i
    label(80,y,name,30)
    for j,(x,value,scale) in enumerate(zip([345,965],vals,[4.5,75])):
        col=['#72dace','#ffbb79'][j]
        svg.append(f'<rect x="{x}" y="{y-23}" width="410" height="20" fill="#253c54"/><rect x="{x}" y="{y-23}" width="{410*value/scale}" height="20" fill="{col}"/>')
        label(x+430,y,f'{value:.3f}',30,col)
label(80,809,'開発5試行  /  小さいほど高精度。操作不成立後も続けた診断値を含む。',27)
label(80,851,'侵入は D02 と water8 のみ。Q は両試行で侵入前に操作が不成立。',26,'#a6bcd1')
(out/'trend.svg').write_text(''.join(svg)+'</g></svg>',encoding='utf8')
