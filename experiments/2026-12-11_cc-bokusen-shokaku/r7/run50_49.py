"""Run50: observe cage and jump decisions; vary only global parameters."""
import math
from run50_262 import Probe,squad,r6,DEST,ProcessPoolExecutor,product

class Observe(Probe):
    def jump(self,e,m):
        if e['id']==40 and not self.pair and e.get('jumps') and self.t>=e.get('jump_at',0):
            other=self.enemies.get(41)
            if other:
                self.pair=dict(t=self.t,upper=e['pos'],lower=other['pos'],
                               distance=math.dist(e['pos'],other['pos']))
        super().jump(e,m)

    def cage(self,pos,u,source=None):
        if source and source['id']==49:
            self.cells.append(dict(t=self.t,pos=pos,occupied=[n for n,y in self.units.items() if y['pos']==pos]))
        return super().cage(pos,u,source)

def run(task):
    frames,retry,minimum,radius,wind=task
    b=Observe(dict(squad.inputs(),seed=50002,model=dict(coin_interval=frames/30,jump_range=radius,coin_windup=wind/30)))
    b.mode='floor'
    b.fish_cost=2
    b.minimum=minimum
    b.pair=None
    b.cells=[]
    b.base_retry=retry
    r=b.run(330)
    details=[]
    for x in b.log:
        k=x['event']
        if ((k in ('burst','kill','block','unblock') and x.get('id') in (41,45,49))
            or (k=='attack' and x['name']==squad.TRAG and 235<x['t']<241)
            or (k=='hit' and x['target']=='彷徨の檻@6,0' and 233<x['t']<246)):
            details.append(x)
    hits=[x for x in b.log if x['event']=='hit' and x['target']==41 and x['source']=='マントラ' and 197<x['t']<204]
    return dict(frames=frames,wind=wind,retry=retry,minimum=minimum,radius=radius,pair=b.pair,cells=b.cells,
                hits=len(hits),trace=details if minimum==45 else [],outcome=r['outcome'],
                stop=b.t,errors=b.errors,leaks=b.leaks,done=b.done,kills=b.kills,life=b.life)

if __name__=='__main__':
    tasks=list(product((52,53),(True,),range(38,47),(2,2.0005,2.001),(15,)))
    tasks+=list(product((52,53),(False,),(45,),(2,),(15,)))
    tasks+=list(product((52,53),(True,),(45,),(2,),range(10,15)))
    with ProcessPoolExecutor(max_workers=4) as p:
        rows=list(p.map(run,tasks))
    for x in rows:
        if x['outcome']=='VICTORY':
            assert (x['done'],x['kills'],x['life'],x['errors'],x['leaks'])==(71,57,1,[],[])
        if x['wind']<15:
            print(x['frames'],x['wind'],x['retry'],x['minimum'],x['radius'],x['pair'],x['hits'],x['outcome'],x['stop'])
    r6.save(DEST/'fish49.json',rows,True)
