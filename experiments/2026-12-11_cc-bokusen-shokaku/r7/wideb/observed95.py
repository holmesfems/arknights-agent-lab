"""Condition on the leading fish seen at ~141.4 s, not a full opening replay."""
from middle95 import chart,setup,branch,trial,TIMES,HERE,json
from front94 import diagonal

def probe():
    a=chart(104,(6,2),(5,0),143.58,150.65,stone_t=108.5)
    ts={42:152.5,43:153.8,44:154.15,45:159,46:159.6}
    a=[dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a) if i<47]
    b=setup(a,3112)
    assert b.run(500,pause=139)==b
    b=branch(b,21,False)
    out=[]
    for mag in (141.5,142,142.5,143,143.58):
        plan=[dict(e,t=mag) if i==40 else e for i,e in enumerate(a)]
        base=b.fork(dict(b.plan,events=plan))
        assert base.run(500,pause=141.4)==base
        for y in (None,1.2,1.4,1.6,1.8):
            for bend in (False,True):
                c=base.fork(base.plan)
                e=c.enemies[76]
                if y is not None:
                    assert e['block']=='彷徨の檻@3,3'
                    # Preserve the forward edge instead of snapping backwards to (3,2).
                    c.remove(e['block'],'death')
                    e.update(pos=(3.,1.),stop=0)
                    c.stage._reroute(e)
                    e.update(pos=(3.,y),_last=(3,2) if y>=1.5 else (3,1),remaining=e['remaining']+y-1)
                    if e['_path'][-1][1]!=(3,1):e['_path'].append(('MOVE',(3,1),None))
                if bend:diagonal(e)
                assert c.run(500,pause=147)==c
                pos=e['pos']
                d=trial(c,*TIMES[79],3.97,.6,0,.18,1.13,resume=True,return_failure=True)
                if not d.errors and not d.leaks:
                    d.shape='tile'
                    d.run(500,pause=180)
                out.append([mag,y,bend,pos,round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok'])
    return out

if __name__=='__main__':
    data=probe()
    (HERE/'observed95.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    for m in sorted(set(r[0] for r in data)):
        print(m,[(r[1],r[4],r[5]) for r in data if r[0]==m and not r[2]])
