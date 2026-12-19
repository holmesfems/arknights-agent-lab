"""Keep Wang and use the refund for Ines before the east group turns west."""
from late116 import *
def start117(seed=3185,t=259.2,pos=(7,2),m=268.2):
    b=late(seed)
    q=[dict(e,pos=[3,0] if e['t']==226.6 else [9,5]) if e['t'] in (226.6,230.8) else e for e in b.plan['events']]
    a=q+[dict(q[42],name='クロージャ',t=258),dict(q[43],pos=list(pos),t=t),dict(q[42],name='イネス',t=t+.68),dict(q[42],name='マントラ',op='skill',slot=3,t=m)]
    return b.fork(dict(b.plan,events=a))
def place(b,seq):
    a=b.plan['events']+[dict(t=t,pos=list(pos),op='device',value='Stone',cost=2) for t,pos in seq]
    return b.fork(dict(b.plan,events=sorted(a,key=lambda x:x['t'])))
def scan(seed):
    b=start117(seed)
    if b.run(500,pause=259.95)!=b:return []
    out=[]
    for t in (260,262,264.2,266,268.4,270,272.6,274,276.8):
        for pos in [(x,y) for x in range(2,9) for y in range(2,6)]+[(2,0),(5,0),(4,0)]:
            h=place(b,[(t,pos)])
            h.run(500,pause=318)
            if h.errors:continue
            out.append([seed,t,pos,h.t,h.kills,h.leaks[0]['id'] if h.leaks else 'ok',
                [e['pos'] for e in h.log if e['event']=='stone' and e['t']>260],
                [(x['name'],x['t']) for x in h.deaths if x['t']>260 and '@' not in x['name']]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,(3185,3208,3238,3269)),[])
    (HERE/'east117.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for s in sorted(set(x[0] for x in data)):
        g=[r for r in data if r[0]==s]
        print(max(g,key=lambda r:(r[3],r[4])),Counter(x[5] for x in g))
