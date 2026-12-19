"""Move the second Magallan activation and third drone together to open the horizontal stone pair."""
from coin_policy import *

def batch(seed,shape='tile'):
    a=chart(104,(6,2),(5,0),145,150.65,stone_t=108.5)
    ts={30:108.51,33:114,42:152.5,48:175.5,50:181,74:265.2}
    a=sorted([dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a)],key=lambda x:x['t'])
    b=WaitStone(start(dict(T,events=a),seed,'launch').plan)
    b.interval_f=9
    assert b.run(500,pause=139)==b
    b=branch(b,21,False)
    out=[]
    for mag,t in [(140.3,156.4),(141.45,156.9),(142,157.4),(142.6,158),(143.5,159),(144,159.5),(145,160.5)]:
        m={40:mag,45:t,46:t}
        q=sorted([dict(e,t=m.get(i,e['t'])) for i,e in enumerate(a)],key=lambda e:e['t'])
        c=b.fork(dict(b.plan,events=q))
        if c.run(500,pause=147)!=c:raise ValueError((mag,c.errors,c.leaks))
        c=trial(c,*TIMES[79],3.97,.6,0,.18,1.13,resume=True)
        c.shape=shape
        r=c.run(500,pause=176)
        accepted=[round(e['t'],2) for e in c.accepted if e.get('value')=='Stone' and 156<e['t']<176]
        if r==c:
            c.shape=b.shape
            c.run(500,pause=250)
        out.append([seed,mag,t,accepted,round(c.t,2),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok'])
    return out
if __name__=='__main__':
    from functools import partial
    import sys
    shape=sys.argv[1] if len(sys.argv)>1 else 'tile'
    assert shape in ('tile','base','radius')
    name='gate_shift.json' if shape=='tile' else f'gate_shift_{shape}.json'
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(partial(batch,shape=shape),range(2900,2932)),[])
    (HERE/name).write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for tag in sorted(set(x[1] for x in data)):
        g=[x for x in data if x[1]==tag]
        print(tag,[sum(len(x[3])==n for x in g) for n in range(3)],[sum(x[4]>t for x in g) for t in (175,200,220,249)],Counter(x[5] for x in g))
