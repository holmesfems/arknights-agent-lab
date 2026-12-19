"""Numerical audit: don't separate frame-derived fish deadlines by a tenth of a microsecond."""
from frame_replay import Model,HERE,json,ProcessPoolExecutor,FILES,rounded
from frame_bind import bind
class Clock(Model):
    align_fish_clock=True
def batch(name):
    p=json.loads((HERE/(name+'.json')).read_text('utf8'))
    rows=[]
    for plan in (p,rounded(p)):
        b=Clock(plan)
        r=b.run(500)
        if b.kills==57 and r['outcome']=='UNKNOWN':
            b=Clock(dict(plan,events=plan['events'][:b.done]))
            r=b.run(500)
        rows.append((b.t,b.kills,r['outcome'],b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else None))
    return rows
def trace(cls):
    b=cls(dict(bind(15,30),seed=1184))
    out=[]
    for cut in [221.61,221.63333334,221.63333341,222]:
        if b.run(500,pause=cut)!=b:break
        out.append((b.t,b.enemies[18].get('_hop'),b.stage.glyphs[(4,3)],b.enemies[50]['hidden']))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        data=dict(zip(FILES,pool.map(batch,FILES)))
    data.update(before=trace(Model),after=trace(Clock))
    (HERE/'fish_clock.json').write_text(json.dumps(data,indent=2),'utf8')
    print(data)
