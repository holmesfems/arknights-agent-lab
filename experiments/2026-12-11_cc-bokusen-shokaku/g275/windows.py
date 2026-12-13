"""Observed windows are queries on completed histories. Never feed them into movement."""
from pathlib import Path
import json
out=Path(__file__).resolve().parent
lines=['# 観測時点の魚候補と檻の状態','','Qの診断。各時刻の直近フレーム。#はモデル内ID、括弧は座標、*は潜行。捕捉列は全種。発光列は±1秒の爆発候補すべて。実機IDへの対応は保留。']
for lab,times in [('D02',[119.5,120.2,121,123.31,133,135.9,140,141.992,145.8,154,160.6,164.03,169.37]),('water8',[119.6,122.05,145.1,149.5,155,156.72])]:
    d=json.loads((out/f'{lab}-Q-trace.json').read_text(encoding='utf8'))
    lines+=['',f'## {lab}','','|観測→計算秒|魚|檻と捕捉ID|挟潮の麻痺値|発光候補ID@秒|','|---|---|---|---|---|']
    for t in times:
        f=min(d['frames'],key=lambda f:abs(f['t']-t))
        fish,holds,marks=[],{},[]
        for i,e in f['enemies'].items():
            if e['name']=='浪裏玄跳' and e.get('pos'):
                fish.append('#'+i+('∗' if e['hidden'] else '')+'(%g,%g)'%tuple(round(x,1) for x in e['pos']))
            if e['name']=='挟潮・来':marks.append(i+'='+str(e['paralysis']))
            if '檻' in str(e['block']):holds.setdefault(e['block'].split('@')[-1],[]).append(i)
        flash=[str(v['id'])+'@'+str(v['t']) for v in d['log'] if v['event']=='burst' and abs(t-v['t'])<=1]
        cols=[fish,['('+k+') '+','.join(h) for k,h in holds.items()],marks,flash]
        lines.append('|'+str(t)+'→'+str(f['t'])+'|'+'|'.join(' '.join(c) or '—' for c in cols)+'|')
(out/'WINDOWS.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
