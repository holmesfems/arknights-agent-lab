"""Report paired, coverage-aware metrics from scored predictions."""
from statistics import correlation, StatisticsError
from math import ceil, comb
from score import HERE,PANELS,ev
import sys

def rank(rows,valid,t):
    data={}
    for k,values in rows.items():
        point=min(values,key=lambda row:abs(row[0]-t),default=None)
        if point and abs(point[0]-t)<=1:
            data[k]=(point[1][0],point[2][0])
    n=len(data)
    top=ceil(n/3)
    out=dict(n=n,eligible=len(valid & data.keys()),top=top,rho=None,retained=None,retained_valid=None)
    if len({x for x,y in data.values()})<2:
        return out
    first=max(x for x,y in data.values())
    winners=[k for k,(x,y) in data.items() if x==first]
    def retention(eligible):
        scores=[data[k][1] for k in eligible]
        def prob(k):
            if k not in eligible:
                return 0
            cut=data[k][1]
            return max(0,min(1,(top-sum(v>cut for v in scores))/scores.count(cut)))
        return ev.avg(prob(k) for k in winners)
    out.update(retained=retention(data),retained_valid=retention(valid & data.keys()),best=winners)
    try:
        out['rho']=round(correlation(*zip(*data.values()),method='ranked'),5)
    except StatisticsError:
        pass
    return out

def change(plans,v):
    def features(name,t):
        seq=[e for e in plans[name]['events'] if e['t']<=t]
        deploy=[e for e in seq if e['op']=='deploy']
        names=[e['name'] for e in deploy]
        return set(names),names,[(e['pos'],e['facing']) for e in deploy],[(e['name'],e['t']) for e in seq if e['op']=='skill']
    a,b=map(features,v['pair'],v['times'])
    return next((label for label,x,y in zip(['配置者集合','配置順・回数','座標・向き','スキル・時刻'],a,b) if x!=y),'その他')

def paired(r,plans,name):
    v=r['ranking'][name]['votes']
    valid={k for k,x in r['trials'].items() if x['valid']}
    rows=r['rows'][name]
    separated=[x for x in v if x['observed']]
    groups={}
    for x in separated:
        groups.setdefault(change(plans,x),[]).append(x['correct'])
    return dict(total=comb(len(rows),2),matched=len(v),different=len(separated),
                hit=sum(x['correct'] for x in separated),
                valid=ev.summary(x['correct'] for x in separated if valid.issuperset(x['pair'])),
                groups={k:ev.summary(g) for k,g in groups.items()},
                landmarks={t:rank(rows,valid,t) for t in (95,120,140,150,160)})

def show(x):
    return '—' if x is None else f'{x:.3f}'
def frac(x):
    return f"{round(x['n']*x['mean'])}/{x['n']}" if x['n'] else '—'
def title(lines,labels):
    lines.extend(['','|'+labels+'|','|'+'---|'*(labels.count('|')+1)])
def row(lines,*items):
    lines.append('|'+'|'.join(str(x) for x in items)+'|')
def metrics(m):
    return (m['n'],show(m['kill_mae']),show(m['dp_mae']),show(m['slots']))

def main(panels,models):
    book={}
    lines=['# 少人数の採点表','', '[採点法・分母・予約手順](design.md)。— は評価不能。枠一致と保持率は0〜1。診断は不成立後の継続を含む。通常列は初エラー前で観測できた範囲。成立は記録された操作列全体について判定。']
    failures=['# 通常モードで成立しなかった入力列','','実戦の失敗を表さない。記録済み入力の初エラー、または未完了時の予測侵入を示す。']
    for panel in panels:
        reports={m:ev.read(HERE/(m+'_'+panel+'.json')) for m in models if m!='AR' or panel=='development'}
        a=reports['A']
        plans={k:ev.read(PANELS[panel]/(k+'.json')) for k in a['trials']}
        assert all(r['rows']['median']==a['rows']['median'] for r in reports.values())
        book[panel]={}
        lines+=['','## '+panel+'（'+str(len(plans))+'試行）','']
        failures+=['','## '+panel]
        title(failures,'予測|試行|記録末秒|通常|初エラーまたは予測侵入')
        title(lines,'モデル|成立|165秒計算秒|診断点|撃破|DP|枠|140秒〜枠|通常点|撃破|DP|枠')
        for m,r in reports.items():
            met=r['metrics']
            row(lines,m,frac(r['valid']),show(r['speed']['mean']),*metrics(met['battle']['all']['micro']),
                show(met['battle']['140']['micro']['slots']),*metrics(met['strict_prefix']['all']['micro']))
            for k,x in r['trials'].items():
                if not x['valid']:
                    err=x['first_error']
                    reason=(str(err[0]['t'])+'秒 '+err[0]['reason']) if err else str(x['first_invasion'])
                    row(failures,m,k,x['end'],x['strict_outcome'],reason.replace('|','/'))
        base={'中央値':'median','最近傍':'neighbor','平均':'mean'}
        for label,key in base.items():
            met=a['metrics'][key]
            row(lines,label,'—','—',*metrics(met['all']['micro']),show(met['140']['micro']['slots']),*['—']*4)
        lines+=['','「照合」は共通時刻が見つかった組。「有差」は実測同点を除いた組。成立ペアは両試行の全入力が成立した場合。通常区間の分母は異なる。']
        title(lines,'モデル|全組|照合|有差|正解|率|成立ペア正解|通常区間正解|変更層別の正解')
        variants=[(m,r,'battle') for m,r in reports.items()]+[(m,a,key) for m,key in base.items()]
        for m,r,key in variants:
            b=paired(r,plans,key)
            book[panel][m]=b
            strict=key=='battle'
            if not strict:
                b['valid']=None
                for loc in b['landmarks'].values():
                    loc.update(eligible=None,retained_valid=None)
            row(lines,m,b['total'],b['matched'],b['different'],b['hit'],show(r['ranking'][key]['mean']),
                frac(b['valid']) if strict else '—',frac(r['ranking']['strict_prefix']) if strict else '—',
                '、'.join(k+' '+frac(v) for k,v in b['groups'].items()))
        title(lines,'秒|予測|試行|候補枠|ρ|実測首位の保持|成立後保持|成立試行')
        for t in (95,120,140,150,160):
            for m,b in book[panel].items():
                v=b['landmarks'][t]
                row(lines,t,m,v['n'],v['top'],show(v['rho']),show(v['retained']),show(v['retained_valid']),v['eligible'] if v['eligible'] is not None else '—')
        if panel=='development':
            lines+=['','### 既存映像ラベルとの照合','','イベントは撃破順の時刻差で個体同定なし。侵入は従来時計とwater8再推定の順。']
            title(lines,'予測|撃破時刻対応|MAE秒|冒頭8体秒|味方在否|侵入種別|侵入対応|侵入秒|改訂秒')
            for m,r in reports.items():
                v=r['video']
                row(lines,m,str(v['event_mae']['n'])+'/'+str(v['observed']),show(v['event_mae']['mean']),show(v['first8']['mean']),
                    frac(v['presence']),frac(v['fish']),v['leak_mae']['n'],show(v['leak_mae']['mean']),show(v['leak_mae_revised']['mean']))
            lines+=['','### 同一個体と断定できない魚の候補','','各欄は条件を満たす生存中のモデルID。∅ は該当なし。初侵入以後の欄は診断継続時の仮想状態。銀灰はsilver7の推定36.8秒でのHP。']
            title(lines,'予測|D02 119.5秒右檻|121秒左 / 右|133秒(3,1)潜行|136秒左檻|145.8秒(4,2) / (3,2)潜行|160.6秒上段実体 x=2〜4|water8 122.05秒右檻|銀灰HP')
            for m in reports:
                d=ev.read(HERE/(m+'_detail.json'))
                def fish(t,test,name='D02'):
                    return ','.join(i for i,f in d[name]['frames'][str(t)]['fish'].items() if test(f)) or '∅'
                def cage(t,x,name='D02'):
                    return fish(t,lambda f:f['block']==f'彷徨の檻@{x},3',name)
                def swimming(t,x,y):
                    return fish(t,lambda f:f['swimming'] and f['pos']==[x,y])
                ash=next(v for k,v in d.items() if k.startswith('silver_'))['frames']['36.8']['ash']
                row(lines,m,cage(119.5,6),cage(121,5)+' / '+cage(121,6),swimming(133,3,1),cage(136,5),
                    swimming(145.8,4,2)+' / '+swimming(145.8,3,2),fish(160.6,lambda f:not f['hidden'] and abs(f['pos'][1])<.5 and 2<=f['pos'][0]<=4),
                    cage(122.05,6,'water8'),ash['hp'] if ash else '退場')
    ev.OUT=HERE
    ev.save('paired.json',book)
    for name,content in [('tables',lines),('invalid',failures)]:
        (HERE/(name+'.md')).write_text('\n'.join(content)+'\n',encoding='utf8')

if __name__=='__main__':
    if '--dry' in sys.argv:
        main(list(PANELS)[:-1],['A','AR'])
    else:
        main([k for k,d in PANELS.items() if ev.read(d/'observed.json')],['A','AR','B','C'])
