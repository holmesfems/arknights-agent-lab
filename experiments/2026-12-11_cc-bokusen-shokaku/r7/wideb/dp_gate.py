"""Look for the first usable stone window before fish 26 exits."""
from dp_pin import *
def test(dr):
    b=setup(1762,103)
    a=[dict(e,pos=list(dr)) if i==67 else e for i,e in enumerate(pin(5610,6060,-6))]
    c=b.fork(dict(b.plan,events=a))
    if c.run(500,pause=237.7)!=c:return []
    rows=[]
    for pos in [(3,0),(3,1),(3,2),(4,2),(4,3),(1,0)]:
        for frame in range(7132,7330,6):
            q=[dict(e,pos=list(pos),t=round(frame/30,7)) if i==68 else dict(e,t=round((frame+123)/30,7)) if i==69 else e for i,e in enumerate(a)]
            d=c.fork(dict(c.plan,events=sorted(q,key=lambda e:e['t'])))
            rows.append((dr,pos,frame,*outcome(d)))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        rows=sum(pool.map(test,[(7,2),(3,1),(4,2),(5,0),(3,2),(4,3)]),[])
    (HERE/'dp_gate.json').write_text(json.dumps(rows),'utf8')
    print(Counter(r[-1] for r in rows),sorted(rows,key=lambda r:-r[-2])[:4])
