"""Human-readable offline reference. No screen coordinates or controller calls."""
from engine import *
import hashlib
p=read(HERE/'plans/bridge.json')
b=Model(p,trace=True)
r=b.run(210)
assert r['complete'] and not b.errors
out=['# Bridge 手動照合表（予測）','','ゲーム内秒。位置は左上原点で右・下が正。DPと残枠は操作直後のモデル値。実機では札・残数・費用を優先する。','',
     '|番号|秒|操作|位置・向き|DP|残枠|石在庫|','|---:|---:|---|---|---:|---:|---:|']
for i,(a,o) in enumerate(zip(p['events'],b.obs)):
    action={'skill':'S'+str(a.get('slot','')),'deploy':'配置','retreat':'撤退','device':''}[a['op']]
    title=a.get('name',a.get('value',''))+' '+action
    out.append(f"|{i}|{a['t']:.2f}|{title}|{a.get('pos','')} {a.get('facing','')}|{o['dp']}|{o['slots']}|{o['stock']}|")
(HERE/'script.md').write_text('\n'.join(out)+'\n','utf8')
save('bridge_prediction.json',dict(plan=hashlib.sha256((HERE/'plans/bridge.json').read_bytes()).hexdigest(),
     status=r['outcome'],leaks=b.leaks,deaths=b.deaths,actions=b.obs,stones=b.checks,
     coin=[x for x in b.log if x['event'] in ('coin','coin_miss')]))

