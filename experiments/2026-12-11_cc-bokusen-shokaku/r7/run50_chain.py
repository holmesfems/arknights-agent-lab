"""Offline Mantra/Suzuran probes. All knobs apply to the entire replay."""
from run50_block import Trial, squad, r6, DEST, ProcessPoolExecutor, math
from run50 import SEEDS
from model import before_joint
from collections import Counter
from itertools import product
M,S=squad.MANTRA,squad.SUZU
SPEC='nearest outside travel flush delay tile'.split()

class Probe(Trial):
    def __init__(self,seed=16,flags=(),mode='floor',offset=0):
        self.flags=set(flags)
        self.pulse_at=None
        self.self_cast=False
        self.mode=mode
        self.fish_cost=2
        self.journal=[]
        self.aim=[]
        plan=before_joint(squad.inputs())
        self.suzu_interval_delta=offset
        super().__init__(dict(plan,seed=seed))
        self.release_on_death=False  # this probe implements its own release variants

    @property
    def cast_deadlines(self):
        return super().cast_deadlines+([self.pulse_at] if self.pulse_at is not None else [])

    def targets(self,u):
        if u['name']==M and u['p'].get('chain'):
            if self.self_cast:
                return []
            if 'tile' in self.flags:
                return [e for e in self.visible() if r6.cell(e['pos']) in u['area']]
        return super().targets(u)

    def cast(self,u):
        self.self_cast=u['name']==M and 'delay' in self.flags
        try:
            super().cast(u)
            if self.self_cast:
                self.pulse_at=round(self.t+.1,7)
        finally:
            self.self_cast=False

    def attack(self,u):
        if u['name']!=S or self.t+1e-8<u['next']:
            return super().attack(u)
        count=len(self.log)
        super().attack(u)
        if any(x['event']=='attack' for x in self.log[count:]):
            u['next']+=self.suzu_interval_delta/30
            shot=next(x for x in self.log[count:] if x['event']=='attack')
            self.aim.append(dict(t=self.t,impact=shot['impact'],target=shot['targets'][0],
                choices=sorted((round(e['remaining'],3),e['id']) for e in self.visible()
                               if self.in_range(e,u))))

    def land(self):
        if 'retarget' in self.flags:
            for launch,(_,u,p,_,targets) in self.windups:
                if (u['name']==S and launch<=self.t+1e-8 and len(targets)==1
                        and targets[0]['id'] not in self.enemies and self.units.get(S) is u
                        and u['p'] is p and self.t>=u['stun']):
                    available=[e for e in self.visible() if self.in_range(e,u)]
                    if available:
                        choice=min(available,key=lambda e:(e['remaining'],e['id']))
                        self.record('reaim',old=targets[0]['id'],new=choice['id'])
                        targets[0]=choice
        super().land()

    def hit(self,n,e,atk,kind,ignore=0):
        alive=e['id'] in self.enemies
        super().hit(n,e,atk,kind,ignore)
        if alive and e['id'] not in self.enemies:
            self.release(e,'death')

    def release(self,e,reason):
        if not e.get('jumps') or not ('flush' in self.flags or reason in self.flags):
            return
        m=self.units.get(M)
        if m and m['p'].get('chain'):
            for _ in range(e['jumps']):
                if not self.emit(e,m,reason):
                    break
        e['jumps']=0
        e.pop('jump_at',None)

    def advance(self,dt):
        old=self.units.get(M)
        if old and old['active'] and self.t>=old['end']:
            for e in list(self.enemies.values()):
                self.release(e,'end')
        super().advance(dt)
        m=self.units.get(M)
        if not m or not m['active']:
            self.pulse_at=None
            return
        if 'flush' in self.flags or 'exit' in self.flags:
            for e in self.enemies.values():
                if e.get('jumps') and not self.affected(e,m):
                    self.release(e,'exit')
        if self.pulse_at is not None and self.t+1e-8>=self.pulse_at:
            self.pulse_at=None
            enemies=self.targets(m)
            if enemies and m['triggers']<3:
                m['triggers']+=1
                for e in enemies:
                    self.paralyze(e,2)

    def paralyze(self,e,count):
        if 'gain' in self.flags and e['para']+count>2 and not e['hidden']:
            m=self.units.get(M)
            if m and m['p'].get('chain') and self.affected(e,m):
                e.pop('jump_at',None)
        super().paralyze(e,count)

    def jump(self,e,m):
        if self.t>=e.get('jump_at',0) and e.get('jumps') and self.emit(e,m,'regular'):
            e['jump_at']=self.t+m['p']['chain_interval']

    def emit(self,e,m,reason):
        choices=[x for x in self.visible() if x is not e
                 and ('outside' in self.flags or self.affected(x,m))
                 and math.dist(e['pos'],x['pos'])<=self.cfg['jump_range']]
        if not choices:
            return False
        x=min(choices,key=lambda a:math.dist(e['pos'],a['pos']) if 'nearest' in self.flags else a['remaining'])
        dist=math.dist(e['pos'],x['pos'])
        lag=0 if 'direct' in self.flags else self.cfg['jump_flight']
        travel=dist/3.2 if 'travel' in self.flags else lag
        e['jumps']-=1
        self.journal.append(dict(t=self.t,src=e['id'],dst=x['id'],reason=reason,left=e['jumps'],
                                 distance=round(dist,3),due=round(self.t+lag+travel,5)))
        for target,delay in ((e,lag),(x,lag+travel)):
            if target['id'] in self.enemies:
                self.pending.append((self.t+delay,m,dict(type='element'),m['atk']*m['p']['chain'],[target]))
        return True

def evaluate(task,detail=False,full=False):
    flags,seed,mode,offset=task
    b=Probe(seed,flags,mode,offset)
    result=b.run(330,pause=None if full else 136)
    killed={x['id']:x['t'] for x in b.log if x['event']=='kill'}
    row=dict(done=b.done,outcome=result['outcome'] if full else 'prefix',total=b.kills,life=b.life,flags=flags,seed=seed,mode=mode,offset=offset,stop=b.t,errors=b.errors,leak=b.leaks[:1],
             fly=[killed.get(i) for i in (20,21,23)],fish=[killed.get(i) for i in (19,18)],
             kills=sum(t<=114.69 and i<len(squad.DATA['spawns']) for i,t in killed.items()),
             slows=[x['t'] for x in b.log if x['event']=='hit' and x['source']==S and x['target']==18])
    if detail:
        row.update(reaim=[x for x in b.log if x['event']=='reaim'],stage=[x for x in b.stage.events if x.get('id') in (18,19)],shots=[x for x in b.aim if 109<x['t']<133],
                   jumps=[x for x in b.journal if 111<x['t']<133],
                   log=[x for x in b.log if 109<x['t']<133 and (x['event'] in ('kill','block','burst','paralyze') or
                        x['event']=='hit' and (x['source']==S or x['target'] in (18,19,20,21,23)))])
    return row

if __name__=='__main__':
    configs=[tuple(k for k,on in zip(SPEC,bits) if on) for bits in product((0,1),repeat=len(SPEC))]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(evaluate,[(c,16,'floor',0) for c in configs]))
    r6.save(DEST/'chain.json',rows,True)
    print(Counter(tuple(round(t,2) if t else None for t in r['fly']) for r in rows).most_common(8))
    print(rows[0],rows[-1])

