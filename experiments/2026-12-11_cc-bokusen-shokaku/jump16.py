"""JP experiment. Port the independently measured R7 Mantra queue to the G28 engine."""
from mid15 import *
class Jump(Nominal):
    # r7/ACCURACY.md, r7/RUN50_CHAIN.md. Use the legacy 3F leg as a
    # separate branch, since G28 aborts a whole flight on loss of the caster's target.
    zone=False
    keep_clock=True
    short_legs=True
    gain=True
    leave=True
    death=True
    def __init__(self,p):
        super().__init__(p)
        if self.short_legs:self.chain_speeds=None
    def cast(self,u):
        ready=u['next']
        super().cast(u)
        if u['name']==MANTRA and self.keep_clock:u['next']=ready
    def paralyze(self,e,count):
        if self.gain and not e['hidden'] and e['para']+count>2:
            m=self.units.get(MANTRA)
            if m and m['active'] and self.affected(e,m):e.pop('jump_at',None)
        super().paralyze(e,count)
    def drain(self,e,m,method):
        before=e['jumps']
        for _ in range(before):
            last=e['jumps']
            e.pop('jump_at',None)
            self.jump(e,m)
            if last==e.get('jumps',0):break
        self.record(method,id=e['id'],sent=before-e.get('jumps',0))
        e.update(jumps=0,_chain_queue=[])
    def hit(self,n,e,atk,kind,ignore=0):
        live=self.enemies.get(e['id']) is e
        super().hit(n,e,atk,kind,ignore)
        if self.death and live and e.get('jumps') and e['id'] not in self.enemies and not e['hidden']:
            m=self.units.get(MANTRA)
            if m and m['active'] and m['p'].get('chain') and self.affected(e,m):
                self.drain(e,m,'jump_death')
    def advance(self,dt):
        super().advance(dt)
        if not self.leave:return
        m=self.units.get(MANTRA)
        for e in tuple(self.enemies.values()):
            if not e.get('jumps'):continue
            if not m or not m['active'] or e['hidden']:e.update(jumps=0,_chain_queue=[])
            elif not self.affected(e,m):self.drain(e,m,'jump_exit')
def trial16(**kw):
    return rotation(**dict(dict(kt2=105.48,it3=77.53,it4=109.71,
        bagcast=129.09,m2=128.82,a2=129.44,cat3=124.16),**kw))
def sim16(p,seed=0,end=199,model=Jump):return sim15(p,seed,end,model)
def intervals(b):
    return [(t,sum(l['t']<=t and l['event']=='kill' and l['id']<57 for l in b.log))
           for t in (43.78,58.7,98.1,121.1,134.8,139.4,149.8,172.3,185.2,195,206,225) if t<=b.t]
if __name__=='__main__':
    for p in (run14(),trial16()):
        b=sim16(p)
        inspect15(b);print(intervals(b))
        print([l for l in b.log if l['event'] in ('jump_exit','jump_death','kill') and l.get('id') in (0,1,2,20,21,23)])
