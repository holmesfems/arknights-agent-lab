"""Export a standalone 16:9 comparison figure from the sealed evaluations."""
from score import HERE,ev

svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" width="1600" height="900" font-family="Yu Gothic, sans-serif"><title>870 少人数戦略の再生検証</title>']
def rect(x,y,w,h,color,r=0):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>')
def label(x,y,value,size,color='#f7f9fd',weight=500):
    svg.append(f'<text x="{x}" y="{y}" font-weight="{weight}" font-size="{size}" fill="{color}">{value}</text>')
muted='#b7c9df'
accent='#ffca79'
colors=['#9cbbea','#f49b89','#6de0cd']
rect(0,0,1600,900,'#0a1828')
label(64,64,'墨染めの書閣  /  評価値870      研究  2.75',26,muted)
label(64,144,'銀灰先行を含む旧10本で改善。新たな8本では逆転',48,weight=700)
label(64,201,'通常モードで記録された全操作が成立した試行数',30,muted)
for j,(panel,card) in enumerate([('secondary','旧追加群   /   銀灰先行9本を含む'),('ice','新予約群   /   水影系列')]):
    x=64+j*752
    rect(x,242,720,443,'#13283e',14)
    label(x+32,301,card,30,weight=700)
    for i,m in enumerate('ABC'):
        y=352+i*107
        r=ev.read(HERE/(m+'_'+panel+'.json'))
        n=len(r['trials'])
        hits=sum(t['valid'] for t in r['trials'].values())
        label(x+32,y,['A   前回','B   人間の判定を反映','C   追加仮説を統合'][i],25,colors[i],600)
        for p in range(n):
            w=504/n
            rect(x+32+w*p,y+18,w-5,25,colors[i] if p<hits else '#304863',3)
        label(x+557,y+38,f'{hits} / {n}',37,colors[i],700)
label(64,761,'新予約群のCは残枠99.6%一致。右の檻がない3本、水影を使えない3本、早期侵入1本。',27,accent,600)
label(64,822,'旧群は開発に使用。新予約群はモデル固定後に開いた既存記録で、全8本が共通の開幕を持つ。',24,muted)
label(64,862,'実機の最初の操作エラーで記録を打ち切り。全操作成立には戦闘途中の記録も含む。',24,muted)
(HERE/'compare.svg').write_text('\n'.join(svg+['</svg>']),encoding='utf8')

