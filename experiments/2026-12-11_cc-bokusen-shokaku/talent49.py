"""Keep the 13 slots, order, swap, costs and input schedule fixed.
Toggle only the attack buff. No Eyja deployments in this comparison."""
from cover48 import *
class Without49(Corner27):
    def __init__(self,p):
        super().__init__(p)
        self.buff[MANTRA]=round(self.buff[MANTRA]-.24,8)
def pair49(seed):
    p=make45(2,exit=188.80)
    assert not any(v.get('name')==EY and v['t']<248 for v in p['events'])
    out=[]
    for cls in [Corner27,Without49]:
        a=sim16(p,seed,248,cls)
        stats=[l for l in a.log if l['event']=='hit'and l.get('source')==MANTRA and isinstance(l.get('target'),int)]
        kills={l['id']:round(l['t'],2)for l in a.log if l['event']=='kill' and l['id']<57}
        z=stat36(a,(seed,cls.__name__))
        z.update(kills=kills,birds=[[kills.get(i) for i in ids] for ids in [(0,1,2),(20,21,23)]],
            checkpoints=[sum(t<=u for t in kills.values()) if a.t>=u else None for u in (43.78,52.91,98.15,144.75,183.2,219.3)],
            damage=[round(sum(l['amount']for l in stats if lo<=l['t']<hi))for lo,hi in [(27,38.33),(38.33,53),(53,100),(100,133.17),(133.17,140)]])
        out.append(z)
    return out
def brief49(rows):
    for s in ('Corner27','Without49'):
        q=[r for r in rows if r['v'][1]==s]
        if not q:continue
        print(s,len(q),[sum(r['t']>=t for r in q) for t in (53,124,145,185,209,220,248)])
        print(q[0]['birds'],q[0]['checkpoints'],q[0]['damage'])
        print(Counter((int(r['t']//10),r['err'][0]['reason']if r['err']else '-')for r in q))
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(5)as pool:
        for j,r in enumerate(pool.map(pair49,range(64))):
            rows+=r
            if j%8==7:save('v8_talent49',rows)
    save('v8_talent49',rows);brief49(rows)
