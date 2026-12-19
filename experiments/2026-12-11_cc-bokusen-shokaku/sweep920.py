"""Alternative (guards/supporters x2), based on BV1f1NL6sEnt, JP account."""
from ink920 import *
M='テンニンカ'
COST.update({M:7,INES:8,ASH:11,CLOSURE:14,T:12,Z:12,BAG:10,TRAG:30,MANTRA:20,EY:19,ASC:20})
EXTRA[M]=custom(M,'先鋒',1565,520,372,0,1,1.3,'◎■',13,22,8,dict(type='none',block=0,dp_total=14))
EXTRA[M].update(slot=1,cd=66)
def roster():
    return {M:1,CLOSURE:2,INES:2,ASH:3,TRAG:2,BAG:3,MANTRA:3,KAL:3,ASC:2,EY:3,T:1,Z:1}
s.inputs=lambda:dict(loadout=roster())
class Sweep(Sim):
    def __init__(self,p):
        super().__init__(p)
        self.dp=self.min_dp=12
        for a in self.spec[ASH]:
            a.update(hp=2498,defense=522)
        self.cat=None
        self.catready=0
    def price(self,n):
        if n in self.relocate:return 0
        return self.prices.get(n,self.roster_costs[n])*(2+min(self.used[n],2))//2
    def advance(self,dt):
        if M in self.units:
            for u in self.units.values():
                if u['base'].get('job')=='先鋒':
                    u['hp']=min(u['max_hp'],u['hp']+28*dt)
        super().advance(dt)
def dev(t,v,x,y):
    return dict(op='device',value=v,t=t,pos=[x,y])
def start():
    return dict(contract='five',loadout=roster(),events=[
        dep(0,CLOSURE,2,2),skill(.2,CLOSURE,2),dep(.45,M,3,3,'up'),
        dep(1.1,INES,7,4),skill(1.25,INES,2),skill(1.6,M,1),
        dep(5.1,ASH,2,0),skill(5.25,ASH),
        dep(7.5,BAG,3,1),ret(7.65,BAG),dep(8,TRAG,5,2,'left'),
        dev(12.5,'Knife',0,4),ret(17,M),dev(18,'Highland',4,3),
        dep(21,KAL,4,1),ret(26,CLOSURE),dep(27,MANTRA,6,2),skill(36.1,MANTRA),skill(37,INES,2)])
def run10(p=None,end=380,seed=0,hz=30,verbose=False):
    p=p or start()
    p['events'].sort(key=lambda a:a['t'])
    b=Sweep(dict(p,seed=seed))
    b.run(end,[],hz)
    if verbose:
        show(b)
        print([(k,round(u['hp']),round(u['sp'],2)) for k,u in b.units.items()])
    return b
if __name__=='__main__':run10(verbose=True)
