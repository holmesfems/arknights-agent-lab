"""Compare recorded inputs to R7. Wait only for small observed skill timing offsets."""
from wideb_audit import HERE, Model, ProcessPoolExecutor, json
from utility import seven, thirteen, S
from run50 import Run50, squad


def trial(task):
    label,seed,wait,*clock=task
    k=int(label[1:])
    if k==50:
        p,obs=squad.inputs(),[]
    else:
        p,obs=(thirteen if label.startswith('S') else seven)(k)
    end=360 if k in (17,27,50) else obs[-1]['t']
    engine=Model if label.startswith('A') else Run50
    p=dict(p,seed=seed,events=[dict(e) for e in p['events']])
    if clock:
        p['model']=dict(p.get('model',{}),align_fish_clock=clock[0])
    edits=[]
    while True:
        b=engine(p)
        r=b.run(end)
        if not wait or not b.errors or b.errors[0]['reason']!='insufficient SP':
            break
        a=p['events'][b.done]
        if a['op']!='skill' or any(i==b.done for i,_ in edits):
            break
        u=b.units[a['name']]
        dt=u['p']['need']-u['sp']
        if not 0<dt<=5/30 or u['p']['recovery']!='natural':
            break
        t=round(a['t']+dt,7)
        if t>end or b.done+1<len(p['events']) and t>p['events'][b.done+1]['t']:
            break
        edits.append([b.done,round(dt,4)])
        a['t']=t
    return dict(run=label,seed=seed,wait=wait,edits=edits,end=end,stop=b.t,
                observed=obs[-1].get('kills') if obs else 57,kills=b.kills,life=b.life,
                outcome=r['outcome'],errors=b.errors[:1],leak=b.leaks[:1],actions=b.done)


if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        labels=['R50',*(f'S{k}' for k in S),*(f'A{k}' for k in (14,15,16,18,19,20,53,54,55,56))]
        rows=list(pool.map(trial,[(k,seed,w) for k in labels
                                  for seed in (0,16) for w in (False,True)]))
    (HERE/'history.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
    for r in rows:
        if r['wait']:
            print(r['run'],r['seed'],r['edits'],round(r['stop'],2),r['outcome'],r['kills'],r['observed'],
                  r['errors'][0]['reason'] if r['errors'] else '')
