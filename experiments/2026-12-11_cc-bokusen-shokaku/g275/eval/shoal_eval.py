"""Open-label sensitivity. Run Q, F separately then report."""
import plus,sys
from plus import ev,HERE,PANELS,digest,paired,intersection,film,title,row,frac,show,metrics
import shoal
def calc(v):
    if v=='F':
        original=shoal.simulate
        def forced(plan,*a,**kw):
            return original(dict(plan,stage=dict(plan.get('stage',{}),fortune_exit=True)),*a,**kw)
        shoal.simulate=forced
    plus.inscription=shoal
    save=ev.save
    def store(name,r):
        assert name.startswith('plus_')
        r.update(engine=v,shoal_sha256=digest(HERE.parent/'shoal.py'),prts_sha256=digest(HERE.parent/'prts_model.py'))
        save(v+'_'+name[5:],r)
    ev.save=store
    plus.assess()
def report():
    out=['# 財と魚字の競合実験','','全38試行は開封済み。Qは経路に高コスト字枠を1マスまで許す近似、Fは隣接魚字あり・空字候補なしで財への例外的浮上も許す仮説。Pは重い経路を禁止。数値は全点診断。成立数は通常。']
    title(out,'群|条件|成立|秒|点数|撃破|DP|枠|ペア')
    for panel in PANELS:
        for v in ['P','Q','F']:
            r=ev.read(HERE/f'{v}_{panel}.json')
            row(out,panel,v,frac(r['valid']),show(r['speed']['mean']),*metrics(r['metrics']['battle']['all']['micro']),frac(r['ranking']['battle']))
    (HERE/'QF.md').write_text('\n'.join(out)+'\n',encoding='utf8')
if __name__=='__main__':
    if sys.argv[1] in ['Q','F']:calc(sys.argv[1])
    else:report()
