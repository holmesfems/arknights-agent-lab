"""Offline 870 Run 50: independent constant-pause runs. IDs only select observations."""
from run50_geometry import Geometry,squad,DEST,r6,SEEDS,ProcessPoolExecutor,product
from collections import Counter

PAUSES=(*range(15,21),22)

class Watch(Geometry):
    cancel_x=None
    def hostile(self,e):
        before=len(self.log)
        super().hostile(e)
        if e['id']==41 and self.cancel_x is None and any(x['event']=='cancel' for x in self.log[before:]):
            self.cancel_x=e['pos'][0]

    def advance(self,dt):
        super().advance(dt)
        e=self.enemies.get(41)
        if e and e['pos'] and e['coins'] and self.started is None and self.cancel_x is not None and e['pos'][0]<self.cancel_x-1e-6:
            self.started=self.t

def run(task):
    period,pause,seed,*wind=task
    windup=wind[0] if wind else 15
    b=Watch(dict(squad.inputs(),seed=seed,model=dict(coin_interval=period/30,coin_windup=windup/30)))
    b.enemy_cancel_f={'浪裏玄跳':15,'抜山':15}
    b.mode='floor'
    b.fish_cost=2
    b.base_retry=True
    b.pause_f=pause
    b.snap_to_center=False
    b.pair=[]
    b.captures=[]
    b.started=None
    assert b.coin_recovery_f==45 and b.cfg['jump_range']==2 and b.cfg['coin_windup']==windup/30
    result=b.run(330)
    trace=[x for x in b.log if x.get('id')==41 and x['t']<195]
    aim=[x for x in trace if x['event']=='aim']
    cancel=next((x for x in trace if x['event']=='cancel'),None)
    win=result['outcome']=='VICTORY' and (b.done,b.life,b.kills)==(71,1,57) and not b.errors and not b.leaks
    extra=dict(windup=windup,cancel_x=b.cancel_x,walk_end=round((aim[1]['t']-cancel['t'])*30,4) if cancel and len(aim)>1 else None) if wind else {}
    return dict(**extra,period=period,pause=pause,seed=seed,win=win,outcome=result['outcome'],stop=b.t,done=b.done,
                life=b.life,kills=b.kills,leak=b.leaks[:1],errors=b.errors[:1],pair=b.pair,
                first=round((b.started-cancel['t'])*30,4) if cancel and b.started else None,
                displacement=round(b.cancel_x-aim[1]['pos'][0],6) if cancel and len(aim)>1 else None,
                shots=[(x['t'],x['target']) for x in trace if x['event']=='coin'])
if __name__=='__main__':
    import sys
    if '--wind' in sys.argv:
        with ProcessPoolExecutor(max_workers=4) as pool:
            data=list(pool.map(run,product((52,53),(19,),(50002,),range(15,21))))
        r6.save(DEST/'wang_wind.json',data,True)
        for x in data:print(x['period'],x['windup'],x['walk_end'],x['displacement'],x['outcome'],x['stop'])
        sys.exit(0)
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(run,product((52,53),PAUSES,(50002,*SEEDS))))
    r6.save(DEST/'wang_sweep.json',rows,True)
    for i in range(0,len(rows),25):
        g=rows[i:i+25]
        print(g[0]['period'],g[0]['pause'],g[0]['first'],g[0]['displacement'],
              Counter(x['outcome'] for x in g),[x['seed'] for x in g if x['win']])

