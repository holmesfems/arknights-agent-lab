"""Generate a silent 16:9 comparison plate from replay data."""
from summarize import book,measures,filtered,MODELS,LABEL,HERE
from html import escape
b=book()
lines=['<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900"><rect width="1600" height="900" fill="#0b1726"/><g font-family="Yu Gothic UI, Meiryo, sans-serif" fill="#f3f7fc">']
def label(x,y,s,size=25,col='#f3f7fc',end=False):
    align='end' if end else 'start'
    lines.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" fill="{col}">{escape(str(s))}</text>')
def bar(x,y,width,ratio,color):
    lines.append(f'<rect x="{x}" y="{y}" width="{width}" height="11" rx="4" fill="#283b55"/><rect x="{x}" y="{y}" width="{round(width*ratio,2)}" height="11" rx="4" fill="{color}"/>')
cols=['#8db9ff','#ffc66c','#5cd7bd']
label(68,63,'墨染めの書閣   /   評価値 870     •     GOAL 2.8',26,cols[2])
label(64,143,'同じ38試行を3つのモデルで再計算',50)
for j,(name,c) in enumerate(zip(['A   2.5','Q   2.75','R   2.8'],cols)):
    label(1000+180*j,137,name,28,c)
label(70,223,'入力群',25)
label(330,223,'全操作成立  /  通常',25)
label(754,223,'撃破誤差  /  診断',25)
label(1140,223,'100秒以降の撃破誤差',25)
peak=max(measures(filtered(r['rows']['battle'],t))['kill_mae'] for rs in b.values() for r in rs.values() for t in [0,100] if any(a[0]>=t for group in r['rows']['battle'].values() for a in group))
for j,(panel,rs) in enumerate(b.items()):
    y=268+107*j
    label(70,y+14,LABEL[panel],29)
    for idx,(v,r) in enumerate(rs.items()):
        c=cols[idx]
        row=y+idx*27
        n=len(r['trials']); valid=sum(x['valid'] for x in r['trials'].values())
        label(274,row,v,19,c)
        bar(330,row-12,263,valid/n,c)
        label(680,row,f'{valid}/{n}',21,c,True)
        for x,low in [(754,0),(1140,100)]:
            m=measures(filtered(r['rows']['battle'],low))
            bar(x,row-12,237,(m['kill_mae'] or 0)/peak,c)
            label(x+323,row,f"{m['kill_mae']:.3f}" if m['n'] else '—',21,c,True)
        if not idx:label(70,y+54,f"100秒以降 {m['n']}点",19,'#9ab0c8')
label(70,830,'すべて既知の入力。全操作成立はクリアを意味しない。AはD02の檻解除先を訂正。',24,'#bccde3')
label(70,869,'撃破は平均絶対誤差（体・短いほど高精度）。診断は操作不成立後も継続。',24,'#bccde3')
(HERE/'comparison.svg').write_text(''.join(lines)+'</g></svg>',encoding='utf8')

