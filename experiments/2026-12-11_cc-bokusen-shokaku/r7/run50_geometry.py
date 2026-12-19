"""Global cage / jump sensitivity, without changing the standard distance test."""
from run50_mid import Retry, squad, r6, DEST, SEEDS, ProcessPoolExecutor, product
import math

class Geometry(Retry):
    coin_recovery_f=45
    pause_f=None
    def hostile(self,e):
        if self.pause_f is None or not e['coins']:
            return super().hostile(e)
        old=self.cfg['cancel_pause']
        try:
            self.cfg['cancel_pause']=self.pause_f/30
            return super().hostile(e)
        finally:
            self.cfg['cancel_pause']=old

    def cage(self,pos,u,source=None):
        prev={i:e['pos'] for i,e in self.enemies.items()}
        old=len(self.log)
        super().cage(pos,u,source)
        for x in self.log[old:]:
            if x['event']!='capture': continue
            for i in x['ids']:
                e=self.enemies[i]
                if self.snap_to_center: e['pos']=tuple(pos)
                if i in (40,41):
                    self.captures.append([self.t,i,prev[i],e['pos']])

    def jump(self,e,m):
        if not self.pair and e['id']==40 and e.get('jumps') and self.t>=e.get('jump_at',0):
            other=self.enemies.get(41)
            if other:
                self.pair=[self.t,math.dist(e['pos'],other['pos'])]
        super().jump(e,m)

def test(task):
    f,center,r,seed,*pause=task
    b=Geometry(dict(squad.inputs(),seed=seed,model=dict(coin_interval=f/30,jump_range=r)))
    b.base_retry=True
    if pause: b.pause_f=pause[0]
    b.mode='floor'
    b.fish_cost=2
    b.pair=[]
    b.captures=[]
    b.snap_to_center=center
    result=b.run(330)
    kills={x['id']:x['t'] for x in b.log if x['event']=='kill'}
    win=result['outcome']=='VICTORY' and (b.done,b.kills,b.life)==(71,57,1) and not (b.errors or b.leaks)
    return dict(pause=b.pause_f,aim=[x['pos'] for x in b.log if x['event']=='aim' and x['id']==41],frames=f,center=center,radius=r,seed=seed,captures=b.captures,pair=b.pair,
                stop=b.t,win=win,lower=kills.get(41),fish=kills.get(49),leak=b.leaks[:1],err=b.errors[:1])

if __name__=='__main__':
    import sys
    walk='--walk' in sys.argv
    tasks=(list(product((52,53),(False,),(2,2.1,2.2),(50002,*SEEDS),(22,)))+
           list(product((52,53),(False,),(2,),(50002,),(15,18,20,24,26,30))) if walk else
           list(product((52,53),(False,True),(2,2.1,2.2),(50002,*SEEDS))))
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(test,tasks))
    assert all(x['stop']>0 for x in rows)
    r6.save(DEST/('geometry_walk.json' if walk else 'geometry.json'),rows,True)
    for i in range(0,len(rows),25):
        g=rows[i:i+25]
        print(tasks[i],sum(bool(x['pair']) for x in g),sum(x['lower'] is not None and x['lower']<235.6 for x in g),sum(x['win'] for x in g),g[0]['stop'])
