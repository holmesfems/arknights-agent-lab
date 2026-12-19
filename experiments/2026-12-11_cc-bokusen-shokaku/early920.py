from open920 import *
def early():
    p=orig()
    p['loadout'][INES]=3
    a=base()['events']
    p['events']=[a[1],*a[3:10]]
    for t,x in zip([0,0,0,.2,.85,1.15,1.25,1.82],p['events']):
        x.update(t=t)
        x.pop("cost",None)
    return p
def report(p,end=115):
    b=test(p,end=end)
    digest(b)
    for a in b.actions:
        x=a['action']
        print(x['t'],x.get('name',x.get('value')),a['before']['dp'],a['after']['dp'])
    print([(l['t'],l['source'],l['id']) for l in b.log if l['event']=='kill'])
    print(b.prices)
    return b
if __name__=='__main__':report(early())
