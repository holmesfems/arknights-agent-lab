"""Offline rescheduling. Preserve input order and all resource checks."""
from copy import deepcopy
from math import ceil
from pathlib import Path
import json,shoal
def adjust(plan,limit=.25):
    p=deepcopy(plan)
    changes=[]
    events=p['events']
    for _ in range(len(events)+1):
        r=shoal.simulate(p,max(165,events[-1]['t']) if events else 165)
        err=next(iter(r['errors']),{})
        if err.get('reason')!='insufficient SP':break
        row=r['log'][-1]
        if row['event']!='sp_shortfall' or row.get('earliest') is None:break
        i=events.index(err['action'])
        t=round((ceil(row['earliest']*30)+1)/30,6)
        if t-plan['events'][i]['t']>limit or (i+1<len(events) and t>events[i+1]['t']):break
        changes.append(dict(**row,new=t))
        events[i]['t']=t
    else:
        raise ValueError('reschedule did not converge')
    return p,dict(changes=changes,result=shoal.brief(r))
if __name__=='__main__':
    out=Path(__file__).resolve().parent/'ready'
    out.mkdir(exist_ok=True)
    report={}
    for path,names in [('g25_data/validation','A01 A03 A05'),('battle_plans','A04'),('g25_data/holdout','C01 F01')]:
        for n in names.split():
            p,report[n]=adjust(shoal.load(f'{path}/{n}.json'))
            (out/(n+'.json')).write_text(json.dumps(p,ensure_ascii=False,indent=2),'utf8')
            print(n,report[n]['changes'],report[n]['result']['valid'],report[n]['result']['first_error'])
    (out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
