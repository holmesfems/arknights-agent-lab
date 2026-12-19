from cc920 import *
from battle import WANG,MAG
L='Lancet-2'
Z='ズィマー'
T='テキサス'
class Ink(Small):
    def __init__(self,p):
        super().__init__(dict(p,operators={EY:EXTRA[EY]}),False)
        self.actions=[]
    def action(self,a):
        d=self.dp
        super().action(a)
        self.actions.append(dict(action=a,before=dict(dp=d),after=dict(dp=self.dp)))
    def price(self,n):
        if n==MAG:return 11*(2+min(2,self.used[n]))//2
        return super().price(n)
    def refresh(self,u,p):
        super().refresh(u,p)
        if u['name']==MANTRA and EY in self.load:u['atk']+=u['base']['atk']*.24*.5
def dep(t,n,x,y,f='right'):
    return dict(t=t,name=n,op='deploy',pos=[x,y],facing=f)
def ret(t,n):return dict(t=t,name=n,op='retreat')
def skill(t,n,s=3):return dict(t=t,name=n,op='skill',slot=s)
def stone(t,x,y):return dict(t=t,op='device',value='Stone',pos=[x,y])
def orig():
    p=json.loads(Path('r7/wideb/last144.json').read_text(encoding='utf8'))
    p['contract']='five'
    p['loadout'].update({L:0,Z:1,T:1,EY:3,ASH:3,SUZU:3})
    for e in p['events']:e.pop('cost',None)
    return p
def first():
    p=orig()
    e=p['events']
    p['events']=e[:6]+[dep(8.8,L,8,3,'up'),ret(9,L)]+e[6:]
    return p
def test(p,seed=0,end=390,hz=30):
    b=Ink(dict(p,seed=seed))
    b.run(end,[],hz)
    return b
if __name__=='__main__':
    b=test(first())
    show(b)
