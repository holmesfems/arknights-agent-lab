"""Validate all saved benchmark rows and render a silent 16:9 scorecard."""
from study import *
from xml.etree import ElementTree
names={'wide':'旧7人案','swap':'交換配置','center':'中央維持','decoy':'中央＋囮'}
lines=['# 7人比較　全条件','','分数は全操作成立。秒と撃破は成立した試行だけの中央値。空欄は対応なし。各行のリンクはエラーとseedを復元できる全件。']
data={}
for m in ('A','Q','R'):
    lines+=['','## '+m,'','|入力|条件|成立|勝利|防衛秒|撃破|不成立理由|','|---|---|---|---|---|---|---|']
    for n in names:
        f=m+'_'+n+'.json'
        d=read(HERE/f)
        assert digest(ROOT/'g275/search/bridge_wide.json' if n=='wide' else HERE/(n+'.json'))==d['plan_hash'],f
        assert all(digest(path(m)/k)==v for k,v in d['hashes'].items()),f
        data[m,n]=d['summary']
        for c,s in d['summary'].items():
            rows=[x for x in d['rows'] if x['cond']==c]
            assert s==summarize(rows)
            assert sorted(x['i']for x in rows)==list(range(s['n']))
            assert s['wins']==0
            fmt=lambda x:'—' if x is None else f'{x:.2f}'
            lines.append(f"|[{n}]({f})|{c}|{s['valid']}/{s['n']}|{s['wins']}|{fmt(s['defense'])}|{fmt(s['kills'])}|"+'、'.join(k+' '+str(v) for k,v in s['errors'].items())+'|')
        print(m,n,[(k,s['valid'],round(s['defense'] or 0,2))for k,s in d['summary'].items()])
(HERE/'TABLES.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" width="1600" height="900"><rect width="1600" height="900" fill="#0c1e30"/><g font-family="Yu Gothic UI, sans-serif">']
def label(x,y,s,sz=28,col='#e8f1f6',bold=500):
    svg.append(f'<text x="{x}" y="{y}" font-size="{sz}" fill="{col}" font-weight="{bold}">{s}</text>')
label(90,78,'墨染めの書閣   /   評価値870    +    GOAL 2.8',28,'#66dbd0')
label(90,164,'7人で石を置き切れるか',64,bold=700)
label(90,228,'操作時刻をそれぞれ ±0.2 秒ずらしたときの全操作成立数　/　各64通り',31)
for j,m in enumerate(['A','Q','R']):
    x=410+j*380
    label(x,326,['2.5   A','2.75   Q','2.8   R'][j],31)
    for i,(n,a) in enumerate(names.items()):
        y=408+i*88
        if j==0:label(90,y,a,33)
        z=data[m,n]['pm0.2']['valid']
        for w,c in [(251,'#233b51'),(251*z/64,'#66dbd0' if i else '#edac6b')]:
            svg.append(f'<rect x="{x}" y="{y-26}" width="{w}" height="23" rx="4" fill="{c}"/>')
        label(x+271,y,str(z),34)
label(90,795,'成立は入力列の完了。全条件でクリアは0件。',36,'#edac6b',700)
label(90,853,'同じ乱数系列を共有したシミュレーション。実機勝率は未測定。',26,'#b0c4d4')
svg.append('</g></svg>')
ElementTree.fromstring(''.join(svg))
(HERE/'timing.svg').write_text(''.join(svg),encoding='utf8')
