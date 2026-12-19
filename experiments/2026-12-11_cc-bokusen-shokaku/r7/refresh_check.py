"""Compare refresh on new capture and on same-cell burst. No live operations."""
from windup import TickProbe, M, F, OUT, r6, detail, ProcessPoolExecutor
from collections import Counter

def replay(path,standard=False):
    p=r6.read(path)
    obs=path.parent.name=='observed'
    rows=[]
    for f in ((30,2) if obs else (30,)):
        for heal in (False,True):
            if standard:
                b=TickProbe(p) if heal else TickProbe(p,heal_on_burst=False)
            else:
                b=TickProbe(p,enemy_windup_f={M:18,F:14},heal_on_burst=heal)
            b.first_tick_f=f
            if obs:row=detail(b)
            else:
                r=b.run(210)
                row=dict(outcome=r['outcome'],stop=round(b.t,4))
            names={x['id']:x['name'] for x in b.log if x['event']=='spawn'}
            row.update(tick=f,heal=heal,
                       restored=[(x['t'],x['pos'],names[x['id']],x['before'],x['hp']) for x in b.log
                                 if x['event']=='cage_heal'],
                       left=[(x['t'],names[x['source']],x['hp']) for x in b.log if x['event']=='hit'
                             and x.get('target')==b.cage_name((3,2)) and x['t']>45])
            rows.append(row)
    return path.stem,rows

if __name__=='__main__':
    import argparse
    from functools import partial
    parser=argparse.ArgumentParser()
    parser.add_argument('--standard',action='store_true')
    standard=parser.parse_args().standard
    run=partial(replay,standard=standard)
    paths=sorted((r6.HERE/'inputs').glob('*.json'))+[r6.HERE/'plans/bridge.json']+sorted((OUT/'inputs').glob('*.json'))
    with ProcessPoolExecutor(max_workers=4) as pool:
        obs=dict(pool.map(run,sorted((OUT/'observed').glob('G3A??.json'))))
        old=dict(pool.map(run,paths))
    r6.save(OUT/('refresh_standard.json' if standard else 'refresh_check.json'),dict(observed=obs,archive=old),True)
    for n,rows in obs.items():print(n,[x['left'] for x in rows])
    for rows in zip(*old.values()):print(Counter(x['outcome'] for x in rows))
