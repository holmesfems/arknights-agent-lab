"""Normal attack total delay sensitivity, from battle start, unchanged block clock."""
from block_order import Probe,squad,r6,DEST,ProcessPoolExecutor,product

class Hits(Probe):
    mode='deployment'
    def attack(self,u):
        if u['active'] or u['name'] not in self.hit_frames:
            return super().attack(u)
        original=u['p']
        u['p']=dict(original,delay=self.hit_frames[u['name']]/30)
        try:
            return super().attack(u)
        finally:
            u['p']=original

def run(pair):
    b=Hits(dict(squad.inputs(),seed=0))
    b.hit_frames=dict(zip((squad.SUZU,squad.TRAG),pair))
    b.run(330,pause=136)
    return dict(delay=pair,kills=[(x['id'],x['source'],x['t']) for x in b.log
                if x['event']=='kill' and x['id'] in (14,15)],
                caught=next((x['t'] for x in b.log if x['event']=='block' and x['id']==19),None),
                leak=b.leaks[:1],errors=b.errors[:1],stop=b.t)

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(run,product(range(7,16),repeat=2)))
    r6.save(DEST/'block_hits.json',rows,True)
    print(len(rows),sum(bool(x['caught']) for x in rows),sum(x['stop']>135.9 for x in rows))
    print([x for x in rows if x['delay'] in ((9,8),(9,15),(15,8),(15,15))])
