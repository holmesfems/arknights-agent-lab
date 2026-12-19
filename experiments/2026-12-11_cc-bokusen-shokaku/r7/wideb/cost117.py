"""Measure single-action alternatives. Replay with the same assumptions as audit117."""
from raw117 import *
CASES={'natural':(N,('dp','late')),'hud':(P,())}
def shifted(plan,index,t):
    a=[dict(e,t=t) if i==index else e for i,e in enumerate(plan['events'])]
    return dict(plan,events=sorted(a,key=lambda e:e['t']))
def measure(job):
    tag,index,t=job
    plan,skip=CASES[tag]
    plan=shifted(plan,index,t)
    b=replay(plan['seed'],plan,skip,watch=True)
    result=report(b)
    row=next((x for x in b.cost_watch.rows if x['t']==t),None)
    check=next((x for x in b.checks if x['t']==t and x['ok']),{})
    auto=check.get('auto')
    fired=next((x['t'] for x in b.log if x['event']=='stone' and x['t']>=t and x['pos']==auto and not x['manual']),None)
    return dict(tag=tag,index=index,t=t,extra=row['extra'] if row else None,
                auto=auto,fired=fired,result=result,total=b.cost_watch.total if result[2]=='VICTORY' and result[3] else None)
def main():
    jobs=[]
    data={}
    for tag,(plan,skip) in CASES.items():
        b=replay(plan['seed'],plan,skip,watch=True)
        result=report(b)
        assert result[2]=='VICTORY' and result[3]
        b.cost_watch.emit()
        data[tag]=dict(result=result,total=b.cost_watch.total,stones=b.cost_watch.rows)
        for row in b.cost_watch.warnings():
            ts={row['best']['t'],row['latest']['t'],row['t']}
            jobs.extend((tag,row['index'],t) for t in sorted(ts))
    with ProcessPoolExecutor(4) as pool:
        data['trials']=list(pool.map(measure,jobs))
    (HERE/'cost117.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    for x in data['trials']:
        print(x['tag'],x['index'],x['t'],x['extra'],x['auto'],x['fired'],x['result'][:3],x['total'])
if __name__=='__main__':main()
