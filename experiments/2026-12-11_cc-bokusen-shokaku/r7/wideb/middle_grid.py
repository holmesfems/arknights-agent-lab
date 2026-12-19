"""Paired scan of Magallan and stone timings from the same state."""
from wait_stone import *
from timing_panel import P
def test(m=198.1,q=(9,4),t=225.5,q2=(3,0),t2=229.6):
 a=[dict(x,t=m) if x['t']==203 else dict(x,t=t,pos=list(q)) if x['t']==225.5 else dict(x,t=t2,pos=list(q2)) if x['t']==229.6 else x for x in P['events']]
 return dict(P,events=sorted(a,key=lambda x:x['t']))

def batch(seed):
    b=WaitStone(dict(P,seed=seed));b.interval_f=9
    assert b.run(500,pause=197)==b
    marks=[b.dp,b.kills,[(i,*[round(v,2) for v in e['pos']],round(e['hp'])) for i,e in b.enemies.items() if i in (30,37,38,39)]]
    rows=[]
    for m in [197,197.5,198.1,198.4,198.7,199,199.5,200,200.5,201,201.5,202,202.5,203]:
        a=b.fork(dict(test(m),seed=seed))
        if a.run(500,pause=224)!=a:
            rows.append((m,-1,a.t,a.kills,a.errors[0]['reason'] if a.errors else a.leaks[0]['id']))
            continue
        for j,args in enumerate([(),((9,4),224.55,(3,0),228.65),((3,0),224.55,(9,4),228.65),((3,1),224.55,(3,0),228.65),((3,3),224.55,(3,0),228.65)]):
            c=a.fork(dict(test(m,*args),seed=seed))
            r=c.run(500,pause=282)
            rows.append((m,j,round(c.t,2),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok'))
    return marks,rows

if __name__=='__main__':
    with ProcessPoolExecutor(9) as pool:
        data=dict(zip(range(456,480),pool.map(batch,range(456,480))))
    (HERE/'middle_grid.json').write_text(json.dumps(data),'utf8')
