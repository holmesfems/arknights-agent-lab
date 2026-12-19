"""Test observed 114.5s variation with identical input times and different RNG."""
from live_compare import *
from dp_panel import ProcessPoolExecutor,Counter
def replay(job):
    k,seed=job
    steps=[x for x in rows(k) if x['op'] not in ('run','until')][:33]
    assert steps[-1]['id']=='drone'
    a=[dict(e,t=x['game_t']) for e,x in zip(T['events'],steps)]
    b=start(dict(T,events=a),seed,'launch')
    b.run(114.5)
    return (k,seed,b.errors[0]['reason'] if b.errors else 'ok',b.kills,b.dp,T['events'][8]['name'] in b.units)
if __name__=='__main__':
    import sys
    ks=list(map(int,sys.argv[1:]))
    with ProcessPoolExecutor(4) as pool:
        data=list(pool.map(replay,[(k,s) for k in ks for s in range(1760,1792)]))
    for k in ks:
        block=[r for r in data if r[0]==k]
        print(k,Counter(r[2:] for r in block))
        (HERE/f'live_variance_{k}.json').write_text(json.dumps(block,ensure_ascii=False),'utf8')
