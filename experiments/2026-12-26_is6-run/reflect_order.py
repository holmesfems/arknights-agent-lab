"""Compare action orders after observing a potentially reflecting target over opening fire."""
from itertools import permutations
from plan import HERE, load, write, scenarios, chart, TEX
from refine import refine


def compute(root=HERE/'b03b'):
    c=load(HERE/'b03b.json')
    sid=c['candidates'][0]
    p=load(root/'report.json')[sid]['steps']
    trials=scenarios(c,sid)
    best=[]
    for order in permutations(range(len(p))):
        # First archer and healer first two. Positions frozen; no combat script coordinates.
        if {p[i][1] for i in order[:2]}!={'ヴァーミル','フィリオプシス'}:
            continue
        paid=0
        plan=[]
        for i in order:
            _,k,q,f=p[i]
            paid+=trials[0].units[k]['cost']
            plan.append((max(.2,paid-trials[0].dp0+.5),k,q,f))
        rr=[m.run(plan) for m in trials]
        rank=(sum(r['reason']!='resolved' for r in rr),max(r['loss'] for r in rr),
              sum(r['loss'] for r in rr),sum(len(r['deaths']) for r in rr),sum(r['sec'] for r in rr))
        best.append((rank,order,plan))
    best.sort()
    rank,order,plan=best[0]
    write(root/'live-revision.chart.json',chart(trials[0],plan,c['battle']))
    write(root/'orders.json',[(k,p) for k,p,_ in best])
    return rank,order,plan


if __name__=='__main__':
    root=HERE/'b03b'
    c=load(HERE/'b03b.json')
    refine(c,load(root/'report.json')[c['candidates'][0]]['steps'],root)
    print(compute())
