from ink920 import *
def plan(t=17.5,u=22,v=32.1,lc=4.22,swap=False,xy=(1,2),wt=(1,1),tr=(4,1),stones=22.2):
    p=first()
    e=p['events']
    e[6]=dep(lc,L,*xy)
    del e[7]
    if swap:e[8],e[9]=e[9],e[8]
    e[8]['t']=t
    e[9]['t']=u
    for a in e[8:10]:a['pos']=list(wt if a['name']==WANG else tr)
    e[15]['t']=v
    del e[18:]
    for i,a in enumerate([a for a in e if a.get('value')=='Stone']):
        a['t']=round(stones+i*4.1,2)
    e.sort(key=lambda x:x['t'])
    return p
def digest(b):
    print(round(b.t,2),b.kills,b.dp,b.errors[:1],b.leaks[:1],[(l['t'],l['name'])for l in b.log if l['event']=='death'])
    print([(i,round(k['hp']),round(k['nerve'])) for i,k in b.enemies.items()][:9])
if __name__=='__main__':
    for p in (plan(),plan(15,20,25.2,swap=True),plan(15,20,28,swap=True,tr=(2,1)),plan(15,20,28,swap=True,tr=(2,2))):
        b=test(p)
        digest(b)
