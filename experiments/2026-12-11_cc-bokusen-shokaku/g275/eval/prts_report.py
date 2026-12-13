"""Summarize open-label matched comparisons without touching earlier panels."""
from plus import HERE, PANELS, ev, digest, paired, intersection, film, title, row, frac, show, metrics

def why(t):
    if t['first_error']:
        e=t['first_error'][0]
        return f"{e['t']}秒 {e['reason']}"
    x=t['first_invasion']
    return f"{x['t']}秒 {x['name']} #{x['id']} 侵入" if x else t['strict_outcome']

def main():
    out=['# 開封後の追加比較 P','','[P](../prts_model.py) は [C+](PLUS.md) に操戈の付与時攻撃力、魚の進入半径0.71・空き字枠のみ・迂回許可・同一マス再試行なし、書字時の攻撃中断を加えた比較。全38本が既知。空中の重複減速に対する仮補正は維持。','',
         '**銀灰先行の早期退場が再発した。** 旧追加10本では8本成立から3本へ減少。Pで成立したのは2.40、10.69、22.12秒で打ち切られた短い3本だけ。新予約群の全操作成立も1/8から0/8へ低下。','',
         '[採点法](design.md)。通常共通点は両モデルが通常モードで採点できた同じ観測。ペアは全点診断の正解数 / 実測有差数。']
    title(out,'群|モデル|成立|165秒計算秒|診断点|撃破|DP|枠|ペア|通常共通点|撃破|DP|枠')
    details,changes,problems={},{},[]
    for panel,d in PANELS.items():
        a=ev.read(HERE/('plus_'+panel+'.json'))
        p=ev.read(HERE/('P_'+panel+'.json'))
        for key in ('detectors','inscription'):
            assert p[key+'_sha256']==a[key+'_sha256']==digest(HERE.parent/(key+'.py'))
        assert p['prts_sha256']==digest(HERE.parent/'prts_model.py')
        assert p['rows']['median']==a['rows']['median']
        assert set(p['trials'])==set(a['trials'])
        plans={k:ev.read(d/(k+'.json')) for k in p['trials']}
        common=intersection([a,p])
        details[panel]=dict(common=common,film=film([a,p]),ranking=paired(p,plans,'battle'))
        for m,r,label in [('C+',a,'A'),('P',p,'C')]:
            row(out,panel,m,frac(r['valid']),show(r['speed']['mean']),*metrics(r['metrics']['battle']['all']['micro']),
                frac(r['ranking']['battle']),common['n'],*[show(z) for z in common[label]])
        for k,t in p['trials'].items():
            old=a['trials'][k]
            if old['valid']!=t['valid']:
                changes[k]=(panel,k,'新たに成立' if t['valid'] else '成立→不成立')
            if not t['valid']:
                problems.append((panel,k,t['strict_outcome'],why(t)))
    out+=['','## 銀灰の切り分け','','旧追加群のうち銀灰先行9本を使い、操戈が付与する攻撃力の参照値だけを切替。6本は33.1秒以後まで観測がある。']
    s=ev.read(HERE/'P_silver.json')
    assert s['sha']==digest(HERE.parent/'prts_model.py')
    title(out,'条件|全9本成立|33.1秒以後の6本成立|銀灰死亡|silver7 36.8秒HP')
    for k,name in [('C+','C+ 基礎値'),('C+ adjusted','C+ 付与時値'),('P base','P 基礎値'),('P','P 付与時値')]:
        data=s['data'][k]
        long=[v for v in data.values() if v['end']>=33.1]
        hp=next(v['hp']['36.8'] for key,v in data.items() if key.startswith('silver_16'))
        row(out,name,sum(x['valid'] for x in data.values()),sum(x['valid'] for x in long),sum(bool(x['deaths']) for x in long),hp or '退場')
    out+=['','[被弾ログ](P_silver.json)。silver7対応のsilver_16dfbでは、クヒツム候補ID4から29.1、31.1、33.1秒に計3回被弾。C+の実損は42、283、283。Pは308.8、643、346.28で死亡。最後の値は残HPで打切り。Pの6本すべてで33.1秒に退場し、67.51〜67.62秒の撤退指示が不成立。 [Silver-01〜03](../../HUMAN_RULINGS.md) の被弾後生存と矛盾する。','','同じ参照値ならC+とPの成立本数は同数。この比較では付与時値の採用が退場再発に十分だった。基礎値に戻すと生存を再現できるが、仕様の確定には至らない。操戈2回の強化を維持したまま、2撃目と防御上昇の終了順、実損・契約補正を再照合する余地がある。','','## 開発映像の診断']
    title(out,'モデル|撃破時刻対応|MAE秒|先頭8体秒|味方在否|侵入種|侵入MAE秒|改訂秒|D02|water8')
    for m,key in [('C+','plus'),('P','P')]:
        r=ev.read(HERE/(key+'_development.json'))
        v=r['video']
        leaks=[r['trials'][k]['first_invasion'] for k in ('D02','water8')]
        row(out,m,str(v['event_mae']['n'])+'/84',show(v['event_mae']['mean']),show(v['first8']['mean']),frac(v['presence']),frac(v['fish']),
            show(v['leak_mae']['mean']),show(v['leak_mae_revised']['mean']),*[f"{l['t']}秒 #{l['id']}" for l in leaks])
    f=details['development']['film']
    out+=['',f"共通{f['n']}件の撃破時刻MAEはC+ {show(f['A'])}秒、P {show(f['C'])}秒。モデル内IDと映像の個体対応は未確定。Pではwater8の最初の侵入が追加魚候補に変わる。魚の選択条件を同時に変更しており、どの条件が侵入を早めたかはこの集計のみでは分離できない。",'','## 操作成立が変わった試行']
    fish=ev.read(HERE/'P_fish.json')
    assert fish['sha']==digest(HERE.parent/'prts_model.py')
    out.pop()
    out+=['## 侵入を早める条件','','[2本の後付け切替](P_fish.json)。各行はPからの単独変更。候補IDは予測上の初侵入者。']
    title(out,'切替|D02|water8|侵入MAE秒')
    for k,label in [('P','P'),('small','進入半径0.3'),('surface','surface'),('wait','wait'),('adjacent','隣接空き探索'),('base','操戈の基礎値'),('C+ fish','魚関連を一括でC+へ')]:
        d,w=[fish['data'][i][k]['leak'] for i in ('D02','water8')]
        row(out,label,*[f"{x['t']}秒 #{x['id']}" for x in (d,w)],show((abs(d['t']-169.37)+abs(w['t']-156.72))/2))
    out+=['','Pのwater8で先頭に来る#76は110.3秒に(5,5)から出た追加魚。半径だけ0.3に戻すと両試行とも時刻誤差が縮むが、D02で119.66秒の右檻撤退が再び不成立になる。Pならこの撤退を通過して141.32秒のDP不足が最初のエラー。water8の122.33秒の水影コピーはどちらでも不成立。両試行とも誤操作後の仮想継続で、半径の決定には使わない。','','## 操作成立が変わった試行']
    title(out,'群|試行|結果')
    for x in changes.values():
        row(out,*x)
    out+=['','## Pの不成立']
    title(out,'群|試行|通常|初エラーまたは侵入')
    for x in problems:
        row(out,*x)
    out+=['','実験フォルダから python -B -X utf8 g275/eval/prts.py、同じ方法で silver.py、prts_fish.py、prts_report.py を各別プロセスで実行。C+の保存済み予測を参照する。P_各群.json に予測、P_matched.json に順位と共通点の比較（A列がC+、C列がP）。']
    ev.OUT=HERE
    ev.save('P_matched.json',details)
    (HERE/'P.md').write_text('\n'.join(out)+'\n',encoding='utf8')

if __name__=='__main__':
    main()

