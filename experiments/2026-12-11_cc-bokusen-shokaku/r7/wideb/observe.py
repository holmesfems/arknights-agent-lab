"""Record only on-screen cues before scheduling each next action."""
from timing_panel import *
def observe(b):
    return dict(kills=b.kills,dp=b.dp,
                fish=''.join('1' if b.stage.glyphs[q]=='Fish' else '0' for q in [(3,2),(4,2),(4,3)]),
                cages=sorted(k.split('@')[-1] for k in b.units if '@' in k and k.startswith('彷徨')),
                bag='バグパイプ' in b.units)

def batch(seed):
    b=WaitStone(dict(P,seed=seed));b.interval_f=9
    assert b.run(500,pause=181)==b
    first=observe(b)
    rows=[]
    for man in [184,185,186,187]:
        a=b.fork(dict(chart((178,man,189.2,203)),seed=seed))
        if a.run(500,pause=197)!=a:continue
        second=observe(a)
        for mag in [198.4,202.5,203]:
            c=a.fork(dict(chart((178,man,189.2,mag)),seed=seed))
            c.run(500,pause=250)
            rows.append([man,mag,second,round(c.t,2),c.kills,c.leaks[0]['id'] if c.leaks else 'invalid' if c.errors else 'ok'])
    return first,rows
if __name__=='__main__':
    seeds=list(range(456,504))
    with ProcessPoolExecutor(10) as pool:
        data=dict(zip(seeds,pool.map(batch,seeds)))
    (HERE/'observe.json').write_text(json.dumps(data),'utf8')
