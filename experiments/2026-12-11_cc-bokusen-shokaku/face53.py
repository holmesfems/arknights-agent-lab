"""Reference #4808 is the last swipe frame. Ethan (5,0) LEFT.
Keep old inputs for reproducing previous measurements. Check target coverage
and record both projectile releases and their actual damage/avoidance."""
from ref52 import *
def orient53(p,face='left',pos=None,ttile=None):
    p=deepcopy(p)
    for a in p['events']:
        if a['op']=='deploy' and a.get('name')==E:
            a.update(facing=face)
            if pos:a.update(pos=list(pos))
        if ttile and a.get('name')==T and a['op']=='deploy' and a['t']>140:a.update(pos=list(ttile))
    return p
def shared53(face='left',**opt):
    u=dict(pre=dict(best48,exit=188.8,k=241.64),eb=272.9,at=298.95,ash=307.44)
    u.update(opt)
    return orient53(ref52(**u),face)
def coins53(b):
    fire=[(round(l['t'],2),l['id'],l['target'])for l in b.log if l['event']=='coin'and l['id']in (31,40,41,54,55)]
    result=[(round(l['t'],2),l['event'],l.get('name',l.get('target')))for l in b.log
       if l['event'] in ('miss','coin_miss','shield','hit','death') and l.get('target',l.get('name'))in (ASC,CLOSURE,battle.CENTER,BAG)and (135<l['t']<140 or 185<l['t']<193)]
    return dict(fire=fire,impact=result)
def stats53(b,v):
    r=stat51(b,v)
    r.update(coins53(b))
    r.update(binds=Counter(l['id'] for l in b.log if l['event']=='ethan_bind' and l['t']<222 and l['id']in (18,19,26)),reach=[sum(l['event']=='kill' and l.get('id',999)<57 and l['t']<=t for l in b.log)if b.t>=t else None for t in (156,163,183,188,201,207,215,244,265,300,315)])
    return r
def run53(seed):
    p=shared53()
    a=sim16(p,seed,140,Corner27)
    rows=[]
    for face in ('left','right'):
        b=fork34(a,shared53(face),427) if alive51(a) else a
        rows.append(stats53(b,(face,seed)))
    return rows
def brief53(rows):
    for f in sorted(set(r['v'][0]for r in rows)):
        a=[r for r in rows if r['v'][0]==f]
        print(f,len(a),[sum(r['t']>=t for r in a)for t in (155,165,183,190,200,209,220,248,265,290,300,310,315,340)],max(d['k']for d in a),sum(d['clear']for d in a))
        print(Counter((int(r['t']//10)*10,r['err'][0]['reason']if r['err']else r['leak'][0][0] if r['leak']else '-')for r in a).most_common(10))
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(6)as ex:
        for i,group in enumerate(ex.map(run53,range(96))):
            rows.extend(group)
            if i%6==5:save('v8_face53',rows)
    brief53(rows)
