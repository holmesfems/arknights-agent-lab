"""Adjust the second cage by several frames and count the resulting glyph layouts."""
from dp_middle import *
def scan(s):
    b=setup(s,103)
    out=[]
    for f in [-12,-6,-3,0,3,6,9,12,14,15,16,18,21,24,27,30]:
        a=[dict(e,t=round(104+f/30,7)) if e['t']==104 else e for e in chart(5550,6075)]
        c=b.fork(dict(b.plan,events=a))
        glyph=None
        if c.run(500,pause=181)==c:
            glyph=''.join('1' if c.stage.glyphs.get(q)=='Fish' else '0' for q in [(3,2),(4,2),(4,3)])
            result=outcome(c)
        else:result=(c.t,'prefix')
        out.append((s,f,glyph,*result))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        rows=sum(pool.map(scan,SEEDS),[])
    (HERE/'dp_cage.json').write_text(json.dumps(rows),'utf8')
    for f in sorted(set(r[1] for r in rows)):
        a=[r for r in rows if r[1]==f]
        print(f,Counter(r[2] for r in a),sum(r[-1]=='ok' for r in a),Counter(r[-1] for r in a).most_common(2))
