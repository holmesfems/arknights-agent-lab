"""Continue the JP setup through the first two coins on each of 3 waves.
Use the upper glyph to intercept a flying enemy. Timestamps are model inputs.
"""
from pack28 import *
def lane29(*,cut=165.4,place=209.29,upper=(1,0),cat5=(9,4),c5=216.28,
           k4=234.32,e2=217.10,m3=238.,bag3=246.3,mn=248.05,ms=258.65,
           c6=265.32,six=(7,0),as4=267.69,**kw):
    p=plan28(**dict(dict(kt=104.7,ct=127.42,b3=128.06),**kw))
    a=p['events']
    if cut:a.extend([dev(cut,'Knife',0,0),dev(place,'Fortune',*upper)])
    if c5:a.append(dev(c5,'Cat',*cat5))
    if e2:a.append(skill(e2,E,2))
    a.extend([skill(k4,KAL,2),ret(m3,INES),dep(m3+.04,M,7,0),skill(m3+.17,M,1),ret(bag3,M),
              dep(bag3+.05,BAG,7,0),ret(mn,BAG),dep(mn+.05,MANTRA,4,3,'up'),skill(ms,MANTRA)])
    if c6:a.append(dev(c6,'Cat',*six))
    if as4:a.append(skill(as4,ASC,2))
    a.sort(key=lambda x:x['t'])
    return p
def view29(p,seed=0,model=Corner27,end=293):
    b=sim16(p,seed,end,model)
    print(round(b.t,3),b.kills,b.dp,b.errors[:1],b.leaks[:1],b.deaths)
    print([(a['action']['t'],a['before']['dp']) for a in b.actions if a['action']['t']>200])
    print([(l['t'],l.get('id',l.get('targets')))for l in b.log if l['t']>210 and l['event'] in ('trigger_cat','kill') and l.get('id',0)<57])
    print([(l['t'],l['id'],l['pos'])for l in b.stage.events if l['op']=='steal' and l['t']>200])
    return b
if __name__=='__main__':view29(lane29())
