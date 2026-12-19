"""Compare grid and early turns for the last two bends only. No global rule change."""
from observe85 import *
from math import dist

def turn(e,early,margin=0):
    path=e['_path']
    if e['air'] or len(path)<2 or path[0][1]!=(4,-1) or path[1]!=('MOVE',(4,0),None):return
    if len(path)<3 or path[2][1] not in ((3,0),(5,0)):return
    def length():
        points=[x[1] for x in path[:3]]+[e['pos']]
        return sum(dist(p,q) for p,q in zip(points,points[1:]))
    before=length()
    x=path[2][1][0]
    y=0
    if x==3 and path[2][2] is None and e['pos'][1]>=early:
        y=early
        path[2]=('MOVE',(3,y),None)
    p=(4+(x-4)*early,y*early)
    path[1]=('MOVE',p,None)
    path[0]=('MOVE',(4+(p[0]-4)*margin,-1+(p[1]+1)*margin),path[0][2])
    e['remaining']+=length()-before

def state(seed):
    a=observed()
    b=setup(a,seed)
    assert b.run(500,pause=139)==b
    b=branch(b,21,False)
    assert b.run(500,pause=147)==b
    c=trial(b,a[41]['t'],a[42]['t'],3.97,.6,0,.18,1.13,resume=True)
    c.shape='tile'
    return c

def compare(seed):
    c=state(seed)
    out=[]
    for early in (0,.25,.5):
        for margin in (0,.25,.5):
            d=c.fork(c.plan)
            for e in d.enemies.values():turn(e,early,margin)
            d.run(500,pause=180)
            out.append([seed,early,margin,round(d.t,3),d.leaks[0]['id'] if d.leaks else 'error' if d.errors else 'ok',
                        [round(r['t'],3) for r in d.log if r['event']=='stone' and r['t']>160]])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(compare,range(3100,3132)),[])
    (HERE/'upper_corner.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for key in sorted(set(tuple(x[1:3]) for x in data)):
        rows=[x for x in data if tuple(x[1:3])==key]
        print(key,Counter((x[3],x[4]) for x in rows).most_common(3),rows[0][-1])
