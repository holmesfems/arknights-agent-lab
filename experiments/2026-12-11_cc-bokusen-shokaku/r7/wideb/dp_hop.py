"""Use drone binding before fish 19 dives, so 50 can enter an empty glyph."""
from dp_middle import *
def scanpos(pos):
    b=setup(1761,196)
    out=[]
    for mag in range(6015,6136,3):
        a=[dict(e,pos=list(pos)) if e['t']==198 else e for e in chart(5550,mag)]
        c=b.fork(dict(b.plan,events=a))
        if c.run(500,pause=221.65)!=c:continue
        state=[(i,e['hidden'],e['pos']) for i,e in c.enemies.items() if i in (19,37,50)]
        out.append((pos,mag,state,*outcome(c)))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(9) as pool:
        rows=sum(pool.map(scanpos,[(3,2),(3,3),(4,2),(4,3),(5,2),(6,1),(6,2),(7,1),(5,0)]),[])
    (HERE/'dp_hop.json').write_text(json.dumps(rows),'utf8')
    print(len(rows),Counter(r[-1] for r in rows),sorted(rows,key=lambda r:-r[-2])[:3])
