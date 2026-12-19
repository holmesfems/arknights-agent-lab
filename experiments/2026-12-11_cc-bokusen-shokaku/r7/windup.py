"""Species windup sensitivity. Both interrupted and completed attacks trigger Trago."""
from tick import TickProbe, OUT, r6, detail, offset
from concurrent.futures import ProcessPoolExecutor
from statistics import mean

M='抜山'
F='浪裏玄跳'

def trial(path):
    p=r6.read(path)
    rows=[]
    for f in (30,2):
        for m,w in [(9,9),(9,14),(18,9),(15,14),(16,14),(17,14),(18,14),(20,14),(22,14)]:
            b=TickProbe(p,enemy_windup_f={M:m,F:w})
            b.first_tick_f=f
            row=detail(b)
            names={x['id']:x['name'] for x in b.log if x['event']=='spawn'}
            row['left']=[round(x['t'],4) for x in b.log if x['event']=='hit'
                        and x.get('target')==b.cage_name((3,2)) and names.get(x['source'])==M and 65<x['t']<90]
            row['cancel']=[x['t'] for x in b.log if x['event']=='cancel' and
                          names.get(x['id'])==M and 104<x['t']<106]
            rows.append(dict(tick=f,m=m,w=w,**row))
    # Isolate the time from capture to impact with the archived diagnostic
    # position shifts. Keep interruption reactions on at all times.
    a=TickProbe(p,enemy_windup_f={M:18})
    a.run(119.55,pause=108.57)
    for e in a.visible():
        if e['name']=='挟潮・来':offset(e,1)
        if e['name']==F and e['pos'][1]<1:offset(e,.2)
    a.first_tick_f=2
    diag=[]
    for w in (9,12,13,14,15,16):
        b=a.fork(p)
        b.enemy_windup_f[F]=w
        diag.append(dict(w=w,**detail(b)))
    return path.stem,dict(full=rows,diag=diag)

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        data=dict(pool.map(trial,sorted((OUT/'observed').glob('G3A??.json'))))
    r6.save(OUT/'windup.json',data)
    obs=r6.read(OUT/'tick_frames.json')
    for group in ('full','diag'):
        for rows in zip(*(v[group] for v in data.values())):
            a=rows[0]
            err=[abs(r['first']-obs[n]['gauges'][0]) for n,r in zip(data,rows) if r.get('first')]
            print(a.get('tick'),a.get('m'),a['w'],len(err),round(mean(err),3) if err else None,
                  sum(bool(r.get('fish')) for r in rows),sum(len(r['hits'])>=2 for r in rows),
                  sum(r.get('states',[0])[-1]==[6,2] for r in rows),rows[3].get('left'),rows[3].get('cancel'))
