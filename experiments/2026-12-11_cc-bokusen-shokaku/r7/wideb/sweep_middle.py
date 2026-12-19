"""Sweep deployable alternatives to the (3,0) stone bottleneck."""
from wideb_audit import PLAN, HERE, Model, ProcessPoolExecutor, json
from itertools import product


def archived(plan, seed):
    """Reproduce the first cooldown-only search, without changing exported charts."""
    return dict(plan, seed=seed, model=dict(keep_mountain_glyph=False))


def chart(spec):
    drone, mag, first, second, mantra, start, delay = spec
    actions = []
    for i,a in enumerate(PLAN['events']):
        if i==40:
            a=dict(a,pos=[3,drone])
        if i==41:
            a=dict(a,t=mag)
        if i==48:
            a=dict(a,pos=list(first),t=161.3)
        if i==49:
            a=dict(a,t=179.6,pos=[8,0])
        if i in (51,58,66,69,71,72):
            continue
        if i==56:
            a=dict(a,t=mantra)
        if i in (47,50,52,54):
            if second==0:
                continue
            j = (47,50,52,54).index(i)
            if j>=second:
                continue
            a=dict(a,t=round(start+4.1*j+(delay if j else 0),3))
        actions.append(a)
    return dict(PLAN,events=sorted(actions,key=lambda a:a['t']))


def batch(args):
    seed, specs, end = args
    base = Model(archived(PLAN,seed))
    if base.run(end,pause=141.3) is not base:
        raise ValueError(base.errors or base.leaks)
    rows = []
    for spec in specs:
        p = chart(spec)
        b = base.fork(archived(dict(p,events=[a for a in p['events'] if a['t']<=end]),seed))
        r = b.run(end)
        rows.append([round(b.t,3),b.kills,r['outcome'],b.leaks[0]['id'] if b.leaks else
                     b.errors[0]['reason'] if b.errors else None,
                     sum(a['event']=='capture' and a['pos']==(4,-1) for a in b.log)])
    return rows


def rank(pool,specs,seeds,end):
    results=list(pool.map(batch,[(seed,specs,end) for seed in seeds]))
    def score(rows):
        return (sum(t>=end and o=='TIMEOUT' for t,k,o,_,c in rows),
                sum(k for t,k,o,_,c in rows),sum(t for t,*_ in rows))
    return sorted([(score(rows),spec,rows) for spec,rows in zip(specs,zip(*results))],reverse=True)


if __name__=='__main__':
    with ProcessPoolExecutor(12) as pool:
        specs=list(product([1],[141.5,144,145,146],[(6,0),(7,0),(3,1)],[2,4],[180],[160.3,161.5,162.7],[0,1.5]))
        top=rank(pool,specs,range(12),190)
        print(top[0],flush=True)
        final=rank(pool,[(*s[:4],mt,*s[5:]) for _,s,_ in top[:5] for mt in (175,181,184,187,192.1666667)],range(12,24),225)
        print(final[0],flush=True)
        for name,data in [('screen',top),('final',final)]:
            (HERE/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False),'utf8')
        (HERE/'candidate.json').write_text(json.dumps(chart(final[0][1]),ensure_ascii=False,indent=2),'utf8')

