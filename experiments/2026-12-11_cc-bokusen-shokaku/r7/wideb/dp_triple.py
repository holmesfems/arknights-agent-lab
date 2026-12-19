"""Keep a stone for 49 while fish 26 is the only occupant of the central loop."""
from dp_middle import *
def triple(drone,mag,shift):
    a=chart(5550,mag)
    return sorted([dict(e,t=103.6) if e['t']==104 else dict(e,pos=list(drone)) if e['t']==198 else dict(e,t=round((round(e['t']*30)+shift)/30,7)) if e.get('value')=='Stone' and 192<=e['t']<=208.24 else e for e in a],key=lambda e:e['t'])
def sweep(shift):
    b=setup(1762,103)
    c=b.fork(dict(b.plan,events=triple((6,1),6075,shift)))
    if c.run(500,pause=197.95)!=c:return []
    out=[]
    for pos in [(6,1),(7,1),(8,0),(7,2),(6,0),(5,0),(9,2)]:
        for mag in range(6024,6110,6):
            d=c.fork(dict(c.plan,events=triple(pos,mag,shift)))
            if d.run(500,pause=214.1)!=d:continue
            armed=(9,0) in d.stones
            out.append((shift,pos,mag,armed,*outcome(d)))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        rows=sum(pool.map(sweep,range(-54,3,6)),[])
    (HERE/'dp_triple.json').write_text(json.dumps(rows),'utf8')
    print(len(rows),sum(x[3] for x in rows),Counter(x[-1] for x in rows),sorted(rows,key=lambda r:-r[-2])[:6])
