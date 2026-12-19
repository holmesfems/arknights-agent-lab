"""Eyjafjalla in the squad vs no caster buff versus a 12-op squad.
Stop after the last shared operation. This is not a clear-rate estimate.
"""
from talent49 import *
best48=dict(exit=188.69,k=238.54,s=255.4,mm=254.95,c6=266.14,dest=[7,2])
def paired50(seed):
    out=[]
    for tag,cls in [('on',Corner27),('off',Without49),('twelve',Corner27)]:
        p=cover48(**best48)
        if tag=='twelve':p['loadout'].pop(EY)
        assert all(a.get('name')!=EY for a in p['events'])
        b=sim16(p,seed,308,cls)
        r=stat36(b,(tag,seed))
        r.update(price=b.prices.get(MANTRA),atk=b.buff[MANTRA],atDeath=round(b.dp,2))
        out.append(r)
    return out
def show50(rows):
    for tag in ('on','off','twelve'):
        a=[d for d in rows if d['v'][0]==tag]
        if not a:continue
        print(tag,len(a),a[0]['price'],a[0]['atk'],[sum(d['t']>=t and (not d['err'] or d['err'][0]['t']>t) for d in a) for t in (145,185,209,220,248,260,280,290,300,305)],max(d['k']for d in a))
    print('off vs twelve',sum(a['t']!=b['t'] or a['k']!=b['k'] for a,b in zip(rows[1::3],rows[2::3])))
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(5) as ex:
        for j,group in enumerate(ex.map(paired50,range(64))):
            rows.extend(group)
            if j%4==3:save('v8_paired50',rows)
    show50(rows)
