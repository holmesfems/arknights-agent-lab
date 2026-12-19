"""Test a visible cage-health decision on paired unseen streams."""
from adaptive import observe,choose,Model
from horizontal import *

def branch(c,mode):
    if mode=='prior':
        return chart()
    hp=c.units.get('彷徨の檻@3,0',{}).get('hp',0)
    return chart(266.5 if mode=='react' and hp==1 else 265.5,281.5,282.6,stone=311.5)

def test(seed):
    b=start(seed,181)
    route,plan=choose(observe(b))
    b=b.fork(dict(plan,seed=seed))
    output=dict(seed=seed,route=route)
    common=b.run(500,pause=265)==b
    if common:
        output['hp']=b.units.get('彷徨の檻@3,0',{}).get('hp',0)
    for mode in ('prior','fast','react'):
        c=b
        if common:
            p=branch(b,mode) if route=='horizontal' else plan
            c=b.fork(dict(p,seed=seed))
            if c.run(500,pause=308)==c:
                if not observe(c)['bag'] or route!='horizontal':
                    t=308.3 if not observe(c)['bag'] else 312
                    c=c.fork(dict(c.plan,events=[dict(e,t=t) if 308<=e['t']<=312 else e for e in p['events']]))
                c.run(500)
        row=dict(end=round(c.t,4),kills=c.kills,cause=c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'clear' if c.kills==57 else 'timeout')
        if row['cause']=='clear' or mode=='react':
            fixed=dict(c.plan,events=c.accepted+[e['action'] for e in c.errors[:1]])
            d=Model(fixed)
            r=d.run(500)
            assert (d.t,d.kills,d.errors,d.leaks,d.life)==(c.t,c.kills,c.errors,c.leaks,c.life)
            if row['cause']=='clear':
                assert r['outcome']=='VICTORY'
                (HERE/f'hp_{mode}_{seed}.json').write_text(json.dumps(fixed,ensure_ascii=False,indent=2),'utf8')
        output[mode]=row
    return output
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        data=list(pool.map(test,range(896,1088)))
    (HERE/'hp_policy.json').write_text(json.dumps(data,indent=2),'utf8')
    for m in ('prior','fast','react'):
        print(m,[sum(x[m]['end']>=t for x in data) for t in (260,280,300,320)],Counter(x[m]['cause'] for x in data),[x['seed'] for x in data if x[m]['cause']=='clear'])
