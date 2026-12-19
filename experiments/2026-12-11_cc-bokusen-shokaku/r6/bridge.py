"""Early Ines timing after paid first hit, preserving the A drone."""
from search import *
from robust import check
q=read(HERE/'plans/branch0.json')
for a in q['events']:
    if a['op']=='retreat' and a['name']=='イネス':a['t']=120.56
    if a['t']==158.2:a['t']=156.4
    if a['t']==158.49:a['t']=156.69
q['events'].sort(key=lambda a:a['t'])
save('plans/bridge.json',q,True)
ids=[i for i,a in enumerate(q['events']) if a['op']=='retreat' and a['name']=='イネス']
print(evaluate(Model(q),210,gate=160))
s=sweep(q,ids,15,210,160)
print(s['stats']['actions'])
save('sweeps/bridge.json',s)
check('bridge')

