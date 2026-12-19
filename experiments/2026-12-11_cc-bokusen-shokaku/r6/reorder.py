"""Alternative to a stalled 141 s DP gate. No overdraw or implicit SP repair."""
from search import *
p=read(HERE/'plans/early.json')
base=snapshot(p,119.56,210)
cases=[]
for j in range(0,83,3):
    for deferred in (False,True):
        q=deepcopy(p)
        for a in q['events']:
            if a['op']=='retreat' and a['name']=='イネス':
                a['t']=round(119.66+j/30,4)
            if deferred and a.get('value')=='Drone' and a['t']>140:
                a['t']=142.2
        q['events'].sort(key=lambda a:a['t'])
        b=base.fork(q)
        r=evaluate(b,210,gate=160)
        cases.append(dict(retreat=round(119.66+j/30,4),deferred=deferred,row=r))
        if not j and deferred:save('plans/reorder.json',q,True)
save('reorder.json',cases)
for flag in (False,True):
    print(flag,[(x['retreat'],x['row']['through'],x['row']['reason']) for x in cases if x['deferred']==flag][::5])

