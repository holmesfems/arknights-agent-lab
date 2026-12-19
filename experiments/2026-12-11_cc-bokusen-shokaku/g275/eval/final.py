"""Open-label checks, no model fitting."""
from score import HERE,PANELS,ev,digest
from compare import paired,frac,show,metrics,title,row
out=['# Q 全38件の追跡','','全点は不成立後の仮想継続を含む。通常は打ち切りまで。保持は上位1/3枠に残る実測首位の割合。—は判別不能。']
bad=[]
for panel,folder in PANELS.items():
    r=ev.read(HERE/f'Q_{panel}.json')
    assert r['shoal_sha256']==digest(HERE.parent/'shoal.py')
    plans={k:ev.read(folder/(k+'.json')) for k in r['trials']}
    p=paired(r,plans,'battle')
    out+=['','## '+panel,'']
    title(out,'全操作成立|全点|撃破|DP|枠|140秒以降枠|通常点|撃破|DP|枠')
    m=r['metrics']
    row(out,frac(r['valid']),*metrics(m['battle']['all']['micro']),show(m['battle']['140']['micro']['slots']),*metrics(m['strict_prefix']['all']['micro']))
    title(out,'全組|照合|有差|正解|成立同士|変更別正解')
    row(out,p['total'],p['matched'],p['different'],p['hit'],frac(p['valid']),'、'.join(k+' '+frac(x) for k,x in p['groups'].items()))
    title(out,'秒|試行|上位枠|ρ|保持|成立のみ保持')
    for t,x in p['landmarks'].items():
        row(out,t,x['n'],x['top'],show(x['rho']),show(x['retained']),show(x['retained_valid']))
    for k,x in r['trials'].items():
        if not x['valid']:
            err=x['first_error']
            v=err[0] if err else x['first_invasion']
            row(bad,panel,k,x['strict_outcome'],v['t'],v['reason'] if err else v['name']+' #'+str(v['id']))
title(out,'群|不成立の試行|状態|秒|理由・侵入候補')
(HERE/'FINAL.md').write_text('\n'.join(out+bad)+'\n',encoding='utf8')
