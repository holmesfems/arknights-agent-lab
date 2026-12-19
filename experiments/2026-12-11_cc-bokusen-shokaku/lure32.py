"""Study 3 placements against a flight clock fitted only to the stage.
These jobs start from scratch. Parameter exploration uses surviving seeds;
use independent new seeds for any reported success probability.
"""
from steal31 import *
def p32(v,*,f=(0,5),start=209.29,stop=212.36,c5=215.84,**kw):
    return p31(**dict(dict(cond31(v),e2=217.62,ft=f,start=start,stop=stop,c5=c5),**kw))
def sample32(pair):
    v,ci=pair
    args=variants[ci]
    p=p32(v,**args)
    b=sim16(p,v[-1],312,Corner27)
    o=summary31(b,(v,ci))
    o.update(birds5=[(i,round(e['hp']),tuple(round(x,2)for x in e['pos']))for i,e in b.enemies.items()if i in(42,43,44)])
    return o
variants=[dict(),dict(start=208.44,stop=211.38),dict(start=208.9,stop=212.02),
    dict(start=209.52,stop=212.5,c5=216.27),dict(f=(0,0)),
    dict(f=(0,0),start=210.01,stop=213.29,c5=216.22),
    dict(f=(0,0),start=209.32,stop=212.45,dc=188.85),dict(start=208.1,stop=211.4,c5=215.8),
    dict(f=(0,0),start=209.42,stop=213.01,k4=236.2),
    dict(f=(0,0),start=208.44,stop=211.38,dc=188.91),
    dict(f=(0,5),start=208.51,stop=211.22,return_at=224.4,to=(1,0)),
    dict(f=(0,5),start=209.4,stop=212.4,return_at=224.4,to=(1,0))]
def inputs32():
    z=json.loads(Path('v8_steal31.json').read_text(encoding='utf8'))
    return [r['v']for r in z if r['stuck']==217.1]
if __name__=='__main__':
    jobs=list(product(inputs32(),range(len(variants))))
    random.Random(32).shuffle(jobs);rows=[]
    with ProcessPoolExecutor(6)as pool:
        for r in pool.map(sample32,jobs,chunksize=2):
            rows.append(r)
            if not len(rows)%80:save('v8_lure32',rows)
    save('v8_lure32',rows)
    print(len(rows),Counter(int(l['t']//10) for l in rows),Counter(str(l['e']) for l in rows))
    print(max(rows,key=rank31))
    print(max(rows,key=lambda r:r['t']))
