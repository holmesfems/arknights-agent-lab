"""Post-opening diagnostic only. Run from experiment root, no changes to the precommitted score."""
import os,sys
from score import HERE,LAB,ev,PANELS,digest
from compare import paired,show,frac,metrics,title,row
from matched import intersection,film
os.environ.pop('G275_MODEL',None)
sys.path.insert(0,str(HERE.parent))
import inscription
import battle

def assess():
    # g25_eval imports battle.simulate inside evaluate(). Bind the module alias
    # after inscription has captured the base engine. One isolated process only.
    sys.modules['battle']=inscription
    ev.OUT=HERE
    read=ev.read
    def input_plan(p):
        data=read(p)
        if p==ev.DEV/'D02.json':
            e,=[x for x in data['events'] if x.get('value')=='ReleaseCage']
            assert e['pos']==[5,3]
            e['pos']=[6,3]
        return data
    ev.read=input_plan
    save=ev.save
    for panel,d in PANELS.items():
        ev.DATA=d.parent
        def output(name,r):
            r['engine']='C+'
            r['detectors_sha256']=digest(HERE.parent/'detectors.py')
            r['inscription_sha256']=digest(HERE.parent/'inscription.py')
            save('plus_'+panel+'.json',r)
        ev.save=output
        ev.evaluate(panel,False)
    ev.read=read
    ev.save=save

def report():
    lines=['# 開封後の追加評価 C+','','新資料に基づく追加モデル [inscription.py](../inscription.py) を全群の開封後に試した。新予約8本も既知。事前固定したCの数値は変更しない。採点は [同じ手順](design.md)。',
           '各群の比較では通常の全操作成立と、有差ペアの診断正解を併記。通常共通点はCとC+がどちらも通常で予測できた点。']
    title(lines,'群|モデル|成立|計算秒|診断点|撃破|DP|枠|ペア|通常共通点|撃破|DP|枠')
    changes,problems,details=[],[],{}
    for panel,d in PANELS.items():
        base=ev.read(HERE/('C_'+panel+'.json'))
        mod=ev.read(HERE/('plus_'+panel+'.json'))
        assert mod['detectors_sha256']==digest(HERE.parent/'detectors.py')
        assert mod['inscription_sha256']==digest(HERE.parent/'inscription.py')
        assert base['rows']['median']==mod['rows']['median']
        common=intersection([base,mod])
        plans={k:ev.read(d/(k+'.json')) for k in base['trials']}
        details[panel]=dict(common=common,film=film([base,mod]),ranking=paired(mod,plans,'battle'))
        for m,r,x in [('C',base,'A'),('C+',mod,'C')]:
            row(lines,panel,m,frac(r['valid']),show(r['speed']['mean']),*metrics(r['metrics']['battle']['all']['micro']),
                frac(r['ranking']['battle']),common['n'],*[show(z) for z in common[x]])
        for k,t in mod['trials'].items():
            previous=base['trials'][k]
            if previous['valid']!=t['valid']:
                changes.append((panel,k,'新たに成立' if t['valid'] else '成立→不成立'))
            if not t['valid']:
                problems.append((panel,k,t['strict_outcome'],str(t['first_error'] or t['first_invasion'])))
    lines+=['','## 開発映像の診断比較']
    title(lines,'予測|時刻対応|撃破時刻秒|各先頭8体MAE秒|在否|侵入種|侵入MAE秒|改訂秒|D02|water8')
    for model in ['C','plus']:
        r=ev.read(HERE/(model+'_development.json'))
        v=r['video']
        row(lines,'C' if model=='C' else 'C+',str(v['event_mae']['n'])+'/84',show(v['event_mae']['mean']),show(v['first8']['mean']),
            frac(v['presence']),frac(v['fish']),show(v['leak_mae']['mean']),show(v['leak_mae_revised']['mean']),
            *[r['trials'][k]['first_invasion'] for k in ('D02','water8')])
    lines+=['','## 操作成立が変わった試行']
    if changes:
        title(lines,'群|試行|結果')
        for x in changes:
            row(lines,*x)
    else:
        lines+=['','なし。']
    lines+=['','## C+の不成立']
    title(lines,'群|試行|結果|初エラーまたは侵入')
    for x in problems:
        row(lines,*x)
    lines+=['','再実行は実験ディレクトリで python -B -X utf8 g275/eval/plus.py。plus_各群.json が予測、生の比較を plus_matched.json に保存。commonのAはC、CはC+（左・右）を表す。']
    (HERE/'PLUS.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    ev.save('plus_matched.json',details)

if __name__=='__main__':
    assess()
    report()


