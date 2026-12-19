"""Late seven-operator alternatives. Each candidate starts with the same known prefix."""
from search import *

def run():
    p=read(HERE/'pre_A13_late.json')['plan']
    base=snapshot(p,153,210)
    cases=[]
    for first,second,when in product([(7,0),(3,3),(6,1),(5,0),(3,2)],
                                     [(6,1),(7,0),(3,3),(3,2),(4,2),None],
                                     [158.2,159.08,160.1]):
        q=deepcopy(p)
        a,b,c,d=q['events'][-4:]
        a['pos']=list(first)
        b['t']=when
        c['t']=round(when+.29,2)
        if second:
            d['pos']=list(second)
            d['t']=max(d['t'],round(c['t']+.3,2))
        else:
            q['events'].pop()
        result=evaluate(base.fork(q),210,gate=164)
        cases.append((result,q))
    # Include a timed follow-up only if the previous commands really completed.
    candidates=[]
    for res,q in cases:
        if not res['actions'] or res['through']<164.2:continue
        for loc in [(6,1),(7,0),(3,3),(3,2),(4,2),(5,1),(4,3)]:
            trial=deepcopy(q)
            due=max(164.2,round(q['events'][-1]['t']+4.2,3))
            trial['events'].append(dict(t=due,op='device',value='Stone',pos=list(loc),cost=2))
            result=evaluate(base.fork(trial),210,gate=164)
            candidates.append((result,trial))
    cases+=candidates
    def rank(x):
        r=x[0]
        return (r['win'],r['actions'],r['through'],r['kills'])
    cases.sort(key=rank,reverse=True)
    save('branches.json',[dict(row=r,tail=q['events'][43:]) for r,q in cases])
    for i,(r,q) in enumerate(cases[:3]):
        print(len(cases),i,r['through'],r['kills'],r['status'],q['events'][43:])
        save('plans/branch'+str(i)+'.json',q,True)
if __name__=='__main__':run()

