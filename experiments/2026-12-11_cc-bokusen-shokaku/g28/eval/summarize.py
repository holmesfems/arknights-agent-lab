"""Derive tables after replay. Bootstraps group whole input sequences, not frames."""
from assess import *
from statistics import mean,quantiles
from random import Random
from compare import title,row,show,frac,metrics
from math import comb
MODELS='AQR'
LABEL=dict(development='開発',validation='旧検証',holdout='旧最終',secondary='旧追加',ice='旧予約')
def book():
    return {panel:{v:ev.read(HERE/f'{v}_{panel}.json') for v in MODELS} for panel in PANELS}
def measures(rows):
    return ev.aggregate(rows)['all']['micro']
def filtered(rows,low=0):
    return {k:[r for r in group if r[0]>=low] for k,group in rows.items()}
def together(results):
    sets=[{(k,t) for k,rs in r['rows']['strict_prefix'].items() for t,x,y in rs} for r in results.values()]
    common=set.intersection(*sets)
    return {v:measures({k:[p for p in rows if (k,p[0]) in common] for k,rows in r['rows']['strict_prefix'].items()}) for v,r in results.items()}
def intervals(results):
    rng=Random(28038)
    units=[]
    for k in results['Q']['trials']:
        vals=[results[v]['rows']['battle'][k] for v in MODELS]
        assert all([(t,x) for t,x,y in m]==[(t,x) for t,x,y in vals[0]] for m in vals)
        units.append([len(vals[0]),*[sum(abs(x[0]-y[0]) for t,x,y in m) for m in vals]])
    vals=[]
    for _ in range(5000):
        n,a,q,r=map(sum,zip(*rng.choices(units,k=len(units))))
        vals.append([a/n,q/n,r/n,(r-q)/n])
    return [f'{q[0]:.3f}〜{q[-1]:.3f}' for arr in zip(*vals) for q in [quantiles(arr,n=40,method='inclusive')]]

def first(t):
    if t['valid']:return '成立'
    if t['first_error']:
        e=t['first_error'][0]
        return str(e['t'])+' '+e['reason']
    e=t['first_invasion']
    return str(e['t'])+' 侵入#'+str(e['id']) if e else t['strict_outcome']

def tables(b):
    page=['# 全38試行の比較','','AはGoal 2.5のD02のみ右に直した版。Qは2.75、Rは2.8。診断は操作エラー後も継続。通常共通は全3モデルが通常でエラー前に返した同じ時刻。時間は秒、枠は一致割合、首位保持は上位1/3枠の同順位按分。—は評価不能。']
    errors=['# 通常モードの全入力列','','時刻と初エラー、または全操作完了前に侵入した敵のモデル内ID。成立と勝利を区別。']
    allrows={v:{} for v in MODELS}
    allvalid={v:[] for v in MODELS}
    for panel,rs in b.items():
        page+=['','## '+LABEL[panel]]
        common=together(rs)
        ci=intervals(rs)
        title(page,'版|成立|165秒計算|診断点|撃破|DP|枠|100秒以降点|撃破|DP|枠')
        for v,r in rs.items():
            rows=r['rows']['battle']
            allrows[v].update({panel+'/'+k:val for k,val in rows.items()})
            allvalid[v].extend(int(t['valid']) for t in r['trials'].values())
            row(page,v,frac(r['valid']),show(r['speed']['mean']),*metrics(measures(rows)),*metrics(measures(filtered(rows,100))))
        title(page,'版|通常点|撃破|DP|枠|通常共通|撃破|DP|枠|診断撃破95%区間')
        for v,r in rs.items():
            row(page,v,*metrics(measures(r['rows']['strict_prefix'])),*metrics(common[v]),ci[MODELS.index(v)])
        page+=['','R−Qの診断撃破MAE差の95%区間は '+ci[-1]+' 体。']
        title(page,'版|全組|照合|有差|正解|成立組|変更別正解')
        for v,r in rs.items():
            p=r['pairs']
            row(page,v,p['total'],p['matched'],p['different'],p['hit'],frac(p['valid']),'、'.join(k+' '+frac(x) for k,x in p['groups'].items()))
        title(page,'秒|版|件数|上位枠|ρ|首位保持|成立のみ保持')
        for sec in ('95','120','140','150','160'):
            for v,r in rs.items():
                m=r['pairs']['landmarks'][sec]
                row(page,sec,v,m['n'],m['top'],show(m['rho']),show(m['retained']),show(m['retained_valid']))
        errors+=['','## '+LABEL[panel]]
        title(errors,'入力|末秒|A|Q|R')
        for k,t in rs['A']['trials'].items():
            row(errors,k,t['end'],*[first(r['trials'][k]) for r in rs.values()])
    title(page,'全群|通常成立|診断点|撃破|DP|枠|100秒以降点|撃破|DP|枠|165秒計算')
    for v,rs in allrows.items():
        row(page,v,frac(ev.summary(allvalid[v])),*metrics(measures(rs)),*metrics(measures(filtered(rs,100))),
            show(mean(t['seconds165'] for panel in b.values() for t in panel[v]['trials'].values())))
    title(page,'開発|撃破対応|秒|先頭8体秒|在否|侵入種|侵入秒|改訂秒')
    for v,r in b['development'].items():
        m=r['video']
        row(page,v,str(m['event_mae']['n'])+'/'+str(m['observed']),show(m['event_mae']['mean']),show(m['first8']['mean']),
            frac(m['presence']),frac(m['fish']),show(m['leak_mae']['mean']),show(m['leak_mae_revised']['mean']))
    for name,lines in [('TABLES',page),('TRIALS',errors)]:
        (HERE/(name+'.md')).write_text('\n'.join(lines)+'\n',encoding='utf8')
def detail():
    out=['# 個体と盤面','','診断の ID は計算内の個体。特に追加魚の番号はモデル間で対応しない。時計はサンプル指定時刻と直前の計算済み時刻を分離した。∗は潜行、末尾括弧内は檻座標またはブロック中の味方。']
    d={v:ev.read(HERE/f'{v}_development_details.json') for v in MODELS}
    for key in ('D02','water8'):
        out+=['','## '+key]
        title(out,'指定秒|版|計算秒|撃破|右檻（全種）|挟潮麻痺/生存|水影HP|トラゴHP|魚ID・位置')
        for t in ('116','117.3','119.6','121','122.05','125.5','133','145.8','154','155','160.6'):
            for v in MODELS:
                f=d[v][key]['checks'][t];es=f['enemies']
                writers=[e for e in es.values() if e[0]=='挟潮・来']
                fishes=['#'+i+('∗' if hidden else '')+'[%g,%g]'%tuple(round(x,1) for x in pos)+('（'+block.split('@')[-1]+'）' if block else '') for i,(name,pos,hp,block,hidden,para) in es.items() if name=='浪裏玄跳' and pos]
                row(out,t,v,f['as_of'],f['kills'],','.join(i for i,e in es.items() if e[3]=='彷徨の檻@6,3') or '—',
                    str(sum(bool(e[5]) for e in writers))+'/'+str(len(writers)),f['hp'].get('水影','—'),f['hp'].get('トラゴーディア','—'),' '.join(fishes))
    title(out,'版|銀灰先行の長尺入力|33.2秒HP|36.8秒HP|39秒HP|29〜34秒のダメージ源IDと実損')
    for v in MODELS:
        rs=ev.read(HERE/f'{v}_secondary_details.json')
        trials=ev.read(HERE/f'{v}_secondary.json')['trials']
        for k,d in rs.items():
            if not k.startswith('silver_') or trials[k]['end']<39:continue
            dmg=['#%s %s秒 %s'%(e['source'],e['t'],e['amount']) for e in d['episodes'] if 29<=e['t']<=34 and e['event']=='hit' and e['target']=='凛御シルバーアッシュ']
            row(out,v,k,*[d['checks'][t]['hp'].get('凛御シルバーアッシュ','退場') for t in ['33.2','36.8','39']],'、'.join(dmg))
    (HERE/'CHECKS.md').write_text('\n'.join(out)+'\n',encoding='utf8')
def switches():
    x=ev.read(HERE/'sensitivity.json')
    out=['# 一条件変更の影響','','defaultに対して各行を個別に適用。20hz、30hzは時間刻み変更。侵入は診断、成立は通常。麻痺はwater8の119.6秒、水影は同122.05秒。銀灰は先行9件。']
    title(out,'設定|変更|開発成立|開発撃破|D02侵入|water8侵入|麻痺数|水影|旧予約成立|旧予約撃破|銀灰成立')
    for k,r in x['results'].items():
        d=r['development'];w=d['data']['water8'];i=r['ice']
        row(out,k,x['variants'][k],d['valid'],show(d['metrics']['kill_mae']),*(str(e['t'])+' #'+str(e['id']) if e else '—' for e in (d['data']['D02']['leak'],w['leak'])),
            len(w['paralyzed']),int(w['shadow']),i['valid'],show(i['metrics']['kill_mae']),r.get('secondary',{}).get('valid','—'))
    (HERE/'SENSITIVITY.md').write_text('\n'.join(out)+'\n',encoding='utf8')
if __name__=='__main__':
    tables(book());detail();switches()

