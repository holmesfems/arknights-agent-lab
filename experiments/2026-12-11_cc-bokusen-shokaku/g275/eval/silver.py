"""Factorial transfer test within C+ and P, secondary silver-only records."""
from plus import HERE,PANELS,ev,digest
import inscription
import prts_model

def evaluate(engine,base):
    d=PANELS['secondary']
    report={}
    for name,points in ev.observations(d).items():
        if not name.startswith('silver_'):
            continue
        plan=ev.read(d/(name+'.json'))
        if base is not None:
            plan.update(model=dict(base_transfer=base))
        end=max(max(points),plan['events'][-1]['t'])
        result=engine.simulate(plan,end,samples=[36.8] if end>=36.8 else [])
        ash=engine.ASH
        hp={x['t']:x['units'].get(ash,{}).get('hp') for x in result['frames'] if x['t']==36.8}
        hits=[e for e in result['log'] if e['event']=='hit' and e.get('target')==ash]
        deaths=[e for e in result['log'] if e['event']=='death' and e['name']==ash]
        report[name]=dict(end=end,valid=result['valid'],hp=hp,first=result['errors'][:1],hits=hits,deaths=deaths)
    return report

if __name__=='__main__':
    ev.OUT=HERE
    pairs=[('C+',inscription,None),('C+ adjusted',inscription,False),
           ('P base',prts_model,True),('P',prts_model,None)]
    obj={}
    for k,engine,base in pairs:
        rows=evaluate(engine,base)
        obj[k]=rows
        print(k,sum(x['valid'] for x in rows.values()),next(v for n,v in rows.items() if n.startswith('silver_16')))
    ev.save('P_silver.json',dict(data=obj,sha=digest(HERE.parent/'prts_model.py')))
