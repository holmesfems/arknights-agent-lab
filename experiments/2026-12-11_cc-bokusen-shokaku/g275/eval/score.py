"""Run one engine per process. No writes outside this directory."""
import os,sys
from pathlib import Path
from reserve import HERE,LAB,digest,json
sys.path.append(str(LAB))
import g25_eval as ev

PANELS = {'development':LAB/'battle_plans','validation':LAB/'g25_data/validation',
          'holdout':LAB/'g25_data/holdout','secondary':LAB/'g25_next/secondary','ice':HERE/'ice'}

def detail(battle,model):
    result={}
    for k,times,folder in [('D02',[119.5,121,133,135.9,136,145.8,154,160.6,164.03],PANELS['development']),
                          ('water8',[122.05,145.1,149.5,155],PANELS['development']),
                          (next(PANELS['secondary'].glob('silver_16*.json')).stem,[29.1,31.1,33.2,36.8,67.4],PANELS['secondary'])]:
        plan=ev.read(folder/(k+'.json'))
        r=battle.simulate(plan,180,True,times)
        data={}
        for f in r['frames']:
            data[f['t']]=dict(fish={i:e for i,e in f['enemies'].items() if e['name']=='浪裏玄跳'},
                              cages={n:[i for i,e in f['enemies'].items() if e['block']==n]
                                     for n in f['units'] if n.startswith(battle.CAGE)},
                              ash=f['units'].get(battle.ASH))
        result[k]=dict(frames=data,first=r['metrics']['cause'],deaths=r['metrics']['deaths'],
                       surfaces=[x for x in r['stage_events'] if x['op']=='surface'])
    ev.save(model+'_detail.json',result)

def main(model,panels):
    assert model in ['A','AR','B','C']
    if 'ice' in panels:
        from panel import manifest,LOCK
        assert manifest()==ev.read(LOCK)
    path=LAB/'g25_next' if model in ('A','AR') else LAB/'g275'
    sys.path.insert(0,str(path))
    os.environ.pop('G275_MODEL',None)
    if model=='B':
        os.environ['G275_MODEL']='B'
    import battle
    assert Path(battle.__file__).resolve().parent==path
    ev.OUT=HERE
    read=ev.read
    def input_plan(p):
        data=read(p)
        if p==ev.DEV/'D02.json' and model!='A':
            e,=[x for x in data['events'] if x.get('value')=='ReleaseCage']
            assert e['pos']==[5,3]
            e['pos']=[6,3]
        return data
    ev.read=input_plan
    if 'development' in panels:
        detail(battle,model)
    save=ev.save
    for panel in panels:
        ev.DATA=PANELS[panel].parent
        def output(name,r):
            r['engine']=model
            r['predictor']={p.name:digest(p) for p in path.glob('battle*') if p.suffix in ('.py','.json')}
            save(model+'_'+panel+'.json',r)
        ev.save=output
        ev.evaluate(panel,False)

if __name__=='__main__':
    main(sys.argv[1],sys.argv[2:] or list(PANELS)[:-1])
