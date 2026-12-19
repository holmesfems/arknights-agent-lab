"""Free the command center tile, generate a neighbour on the occupied tile."""
from return94 import *
from single_gate import replay82

def plan():
    a=chart(104,(6,2),(5,0),143.5,150.65,stone_t=108.5)
    ts={42:152.5,43:153.8,44:154.15,45:159,46:159.6,48:174.3,50:181,74:265.2}
    return [dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a) if i!=47]

def side(a,t):
    if not t:return a
    return sorted([e for e in a if not (e['t']>160 and e.get('name')=='クロージャ')]+[
        dict(t=t-.2,op='retreat',name='クロージャ'),
        dict(a[46],t=t,pos=[2,0])],key=lambda e:e['t'])

def batch(seed):
    a=plan()
    b=replay82(a,seed)
    b.shape='tile'
    b.run(500,pause=161)
    out=[]
    for mode in ('base','diagonal','single'):
        for t in (0,165.5,166.5,167.5,168.5):
            auto=None
            if b.errors or b.leaks:c=b
            else:
                c=b.fork(dict(b.plan,events=side(a,t)))
                if mode!='base':
                    for e in c.enemies.values():diagonal(e)
                if mode=='single':
                    c.shadow=c.shadow-c.units['イネス']['area']
                if c.run(500,pause=176)==c:
                    c.shape='base'
                    c.run(500,pause=250)
                auto=next((z.get('auto') for z in c.checks if z['t']==t and z['q']==(2,0)),None)
            out.append([seed,mode,t,round(c.t,3),auto,
                        c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok'])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3100,3124)),[])
    (HERE/'side96.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for key in sorted(set(tuple(r[1:3]) for r in data)):
        g=[r for r in data if tuple(r[1:3])==key]
        print(key,sum(r[4]==(3,0) for r in g),[sum(r[3]>t for r in g) for t in (175,190,200,220,249)],Counter(r[5] for r in g).most_common(3))
