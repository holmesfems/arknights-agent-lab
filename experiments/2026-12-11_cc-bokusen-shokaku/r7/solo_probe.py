"""Compare overflow on an isolated enemy vs waiting for a second target."""
from utility import *

class Solo(Trial):
    def jump(self,e,m):
        before=e.get('jumps',0)
        super().jump(e,m)
        if before and e.get('jumps')==before and self.t>=e.get('jump_at',0) and self.isolated:
            e['jumps']-=1
            e['jump_at']=self.t+m['p']['chain_interval']
            self.record('solo',id=e['id'])
            self.pending.append((self.t+self.cfg['jump_flight'],m,dict(type='element'),m['atk']*m['p']['chain'],[e]))

def simulate(task):
    k,mode,seed,solo=task
    p=thirteen(k)[0] if k!=50 else squad.inputs()
    b=Solo(dict(p,seed=seed));b.mode=mode;b.fish_cost=2;b.isolated=solo
    r=b.run(330 if k in (17,27,50) else 134,samples=(60,73,105.91,133.04))
    events=[(x['t'],x['event'],x['id'],x.get('target',x.get('total'))) for x in b.log
        if x['event'] in ('absorb','kill','burst','solo','nerve') and x.get('id') in (6,12,63,64)
        and (x['event']!='nerve' or x['id']==64 and x['t']<70)]
    return dict(k=k,mode=mode,seed=seed,solo=solo,outcome=r['outcome'],stop=b.t,done=b.done,
        kills=b.kills,leak=b.leaks[:1],error=b.errors[:1],events=events,
        samples=[(x['t'],x['kills']) for x in b.frames])
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(simulate,product((17,27,50),('deployment','floor'),(50002,*SEEDS),(False,True))))
    r6.save(OUT/'solo_probe.json',rows,True)
    print(Counter((x['k'],x['mode'],x['solo'],x['outcome']) for x in rows))
