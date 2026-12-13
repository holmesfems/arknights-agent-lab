"""Generate 7-person simulation inputs. The timing margins are open-loop."""
from study import ROOT,HERE,save,read
def build(swap=True,start=20.35,gap=4.42,late=113.55,delay=90.5,mag=121.7,trag=117.2,man=97,drone=(3,2),flip=False):
    p=read(ROOT/'g275/search/bridge_wide.json')
    es=p['events']
    for e in es:
        t=e['t']
        if not swap and e.get('pos') in [[1,1],[2,1]]:e['pos'][0]=3-e['pos'][0]
        if e.get('value')=='Drone':e['pos']=list(drone)
        e['t']={15.93:16.1,18.91:19.1,85.48:86.25,87.14:88,88.84:delay,121.7:mag,118:trag,97:man,45.3:47,50.73:51.5}.get(t,t)
    stones=[e for e in es if e.get('value')=='Stone']
    for i,e in enumerate(stones[:6]):
        e['t']=round(start+i*gap,3)
    if flip:stones[3]['pos']=[9,3]
    for i,e in enumerate(stones[-6:]):
        e['t']=round(late+i*4.44,3)
    if not swap:es.remove(stones[6])
    p['events']=sorted(es,key=lambda e:e['t'])
    return p
if __name__=='__main__':
    save('swap.json',build(man=95.8,trag=110,mag=124.75))
    save('center.json',build(False,man=95.8,trag=116.7,mag=124.75))


    center=build(False,man=95.8,trag=116.7,mag=124.75)
    d=read(ROOT/'g275/D02_right.json')['events']
    center['events'] += [dict(d[-10],t=141.55),dict(d[-9],t=148.6),dict(d[-7],t=149.45,pos=[7,0]),dict(d[-8],t=150.25)]
    save('decoy.json',center)
    for n in [4,5]:
        p=build()
        st=[e for e in p['events'] if e.get('value')=='Stone']
        st[6]['t']=45.3
        p['events']=[e for e in p['events'] if e['t']<=45.3 and e not in st[n:6]]
        save(f'left{n}.json',p)
    d02=read(ROOT/'g275/D02_right.json')
    d02['events']=[e for e in d02['events'] if e['t']<=125]
    save('right.json',d02)
    d02['events']=[e for e in d02['events'] if e.get('value')!='ReleaseCage']
    save('hold.json',d02)

