"""Last two Wangcai. Probe simultaneous aggro before #55 leaves the east edge."""
from late116 import *
def pair(seed):
    b=late(seed)
    q=[dict(e,pos=[3,0] if e['t']==226.6 else [9,5]) if e['t'] in (226.6,230.8) else e for e in b.plan['events']]
    b=b.fork(dict(b.plan,events=q))
    if b.run(500,pause=257)!=b:return
    for t in (258.85,259.2,259.6,260,260.5):
        for pos in ([7,1],[7,2],[7,3]):
            events=q+[dict(q[42],name='ウァン',t=258),dict(q[43],pos=pos,t=t),dict(q[42],name='イネス',t=t+.68),dict(q[42],name='マントラ',op='skill',slot=3,t=268.2)]
            h=b.fork(dict(b.plan,events=events))
            h.run(500,pause=330)
            coins=[(x['id'],x['t'],x['target']) for x in h.log if x['t']>258 and x['event']=='coin']
            yield [seed,t,pos,coins,h.t,h.kills,h.errors,h.leaks]
if __name__=='__main__':
    rows=[r for s in (3185,3208,3238,3269) for r in pair(s)]
    (HERE/'pair116.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    print(Counter((r[1],tuple(r[2])) for r in rows if [x[2] for x in r[3]]==['イネス']*2))
    print(max(rows,key=lambda x:x[4]))
