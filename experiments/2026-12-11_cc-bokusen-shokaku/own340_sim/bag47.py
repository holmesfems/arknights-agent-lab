"""Compare video finisher variants from the same surviving prefixes."""
from own340_sim.validate47 import *
BAG='バグパイプ'
ASC='アスカロン'
MAN='マントラ'
model=type(b)
original=model.mantra_trigger
def trace(self,u):
    before=len(self.log)
    original(self,u)
    for row in self.log[before:]:
        if row['event']=='paralyze':
            row['trigger']=u['name']
model.mantra_trigger=trace
def tail(k,late,bag):
    ev=[a for a in strat(k) if a.get('name')!=ASC]
    ev.append(skill(342.8 if late else 322.4,ASC))
    if bag:
        ev.extend([ret(340,'サイラッハ'),dict(dep(342.9,BAG,(7,1)),facing='up')])
    return sorted(ev,key=lambda a:a['t'])
def test(arg):
    i,x,k=arg
    start=prep(x)
    ops=tail(k,False,False)
    d=fork34(start,dict(v,events=[a for a in start.plan['events'] if a['t']<=290]+ops),322.3,None if i is None else lambda z:z.rng.seed(i))
    rows=[]
    for late,bag in [(False,False),(False,True),(True,False),(True,True)]:
        ev=[a for a in tail(k,late,bag) if a['t']>322.3]
        g=play(d,ev,450)
        rows.append(dict(seed=i,x=x,k=k,late=late,bag=bag,t=g.t,win=g.victory(),kills=g.kills,errors=g.errors,leaks=g.leaks,log=[a for a in g.log if a['t']>=340 and (a['event'] in ('wait','skip','skill','retreat','deploy','death') or a.get('trigger')==BAG)],attacks=g.stats[BAG]['attacks']-d.stats[BAG]['attacks']))
    return rows
if __name__=='__main__':
    from multiprocessing import Pool
    old=json.loads((OUT/'validate47.json').read_text(encoding='utf8'))
    cases=[(None,-1,1)]+[tuple(a[:3]) for a in old if a[2]!=0 and a[4]>322.3]
    with Pool(3) as pool:rows=sum(pool.map(test,cases,chunksize=2),[])
    (OUT/'bag47.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    print(len(cases))
    for k in [1,5]:
        for late in (False,True):
            for bag in (False,True):
                rr=[r for r in rows if r['seed']!=None and r['k']==k and r['bag']==bag and r['late']==late]
                print(k,late,bag,len(rr),sum(r['win'] for r in rr),sum(bool(r['errors']) for r in rr),sum(any(a.get('trigger')==BAG for a in r['log']) for r in rr))
