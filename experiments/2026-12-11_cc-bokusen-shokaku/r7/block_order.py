"""Offline sensitivity probes. Only observations select individual enemies."""
from run50_block import Trial,squad,DEST,r6,ProcessPoolExecutor,math
from run50 import SEEDS,Model,OUT
from replay import ReturnStage
from collections import Counter
from itertools import product

class LateDive(ReturnStage):
    # Local counterfactual only: queue an uncontested entry until assignment.
    def _dive(self,e,p,now):
        if not e.get('_returning') and self.glyphs.get(p)=='Empty':
            self.pending.setdefault(e['id'],(e,p,now))
        else:
            super()._dive(e,p,now)

class Probe(Trial):
    fish_cost=2
    hold=False
    def advance(self,dt):
        if self.hold:
            self.held=[(e['block'],i,e['need']) for i,e in self.enemies.items() if e.get('block') in self.units]
        super().advance(dt)
    def assign(self,free,candidates):
        if self.hold:
            for n,i,need in self.held:
                if n in free and i not in self.enemies:
                    free[n]=max(0,free[n]-need)
        super().assign(free,candidates)
        if isinstance(self.stage,LateDive):
            for e,p,t in self.stage.pending.values():
                if e['id'] in self.enemies and not e['block']:
                    assert self.stage.glyphs[p]=='Empty'
                    ReturnStage._dive(self.stage,e,p,t)
            self.stage.pending.clear()
    def scan_due(self,u):
        if self.mode!='nearest':
            return super().scan_due(u)
        slot=(math.floor(self.t*30+3e-6)-round(u['deployed']*30))//3
        slot=max(0,slot)
        if slot==u.get('_trial_slot'):return False
        u['_trial_slot']=slot
        return True

def probe(task):
    mode,hold,seed,delta=task
    p=dict(squad.inputs(),seed=seed)
    a=next(x for x in p['events'] if x.get('name')==squad.HOS and x['op']=='deploy')
    a['t']=round(a['t']+delta/30,7)
    b=Probe(p)
    b.mode,b.hold=mode,hold
    b.run(330,pause=136)
    return dict(mode=mode,hold=hold,seed=seed,delta=delta,
        caught=next((x['t'] for x in b.log if x.get('id')==19 and x['event']=='block'),None),
        kills=[x['t'] for x in b.log if x.get('id') in (14,15) and x['event']=='kill'],
        stopped=b.t,leak=[x['id'] for x in b.leaks],errors=b.errors[:1])

def local(task):
    mode,hold,late=task
    b=Probe(dict(squad.inputs(),seed=0))
    b.mode=mode
    b.run(330,pause=108.82)
    b.hold=hold
    if late:
        assert type(b.stage)==ReturnStage
        b.stage.__class__=LateDive
        b.stage.pending={}
    b.run(330,pause=108.88)
    e=b.enemies[19]
    return dict(mode=mode,hold=hold,late=late,block=e['block'],pos=e['pos'],hidden=e['hidden'],
        at=next((x['t'] for x in b.log if x.get('id')==19 and x['event']=='block'),None))

class Archive(Model):
    def scan_due(self,u):
        return Trial.scan_due(self,u) if self.mode=='floor' else super().scan_due(u)

def archive(item):
    key,p=item
    out={}
    for mode in ('deployment','floor'):
        b=Archive(p)
        b.mode=mode
        result=b.run(210)
        out[mode]=dict(result=result['outcome'],stop=b.t,done=b.done,kills=b.kills,
                       leak=b.leaks[:1],errors=b.errors[:1])
    return key,out

if __name__=='__main__':
    modes=['deployment','nearest','floor']
    with ProcessPoolExecutor(max_workers=5) as pool:
        plans={p.stem:r6.read(p) for folder in (r6.HERE/'inputs',OUT/'inputs') for p in sorted(folder.glob('*.json'))}
        plans['bridge']=r6.read(r6.HERE/'plans/bridge.json')
        old=dict(pool.map(archive,plans.items()))
        loc=list(pool.map(local,product(('deployment','floor'),(False,True),(False,True))))
        rows=list(pool.map(probe,product(modes,(False,True),SEEDS,[0])))
        shift=list(pool.map(probe,product(modes,[False],[0],range(-3,4))))
    r6.save(DEST/'block_order.json',dict(local=loc,whole=rows,shift=shift,archive=old),True)
    print([(x['mode'],x['hold'],x['late'],x['at']) for x in loc])
    print(Counter((x['mode'],x['hold'],tuple(x['leak']),bool(x['errors'])) for x in rows))
    print([(x['mode'],x['delta'],x['caught']) for x in shift if x['caught']])
