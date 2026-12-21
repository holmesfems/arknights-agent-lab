from own340_sim.pairs1704 import *
def check(asc):
    q=variant(asc=asc,tile=None)
    q['events']=sorted([dict(e,t=225.) if e['t']==219.16 else e for e in q['events']],key=lambda e:e['t'])
    c=fork34(base,q,238.6,lambda z:z.rng.seed(108565))
    b=fork34(c,q,285.5,adjust)
    print(b.dp,b.kills,b.reserved(),b.stones.keys())
    print([(x['t'],x['event'],x.get('name',x.get('id'))) for x in b.log if x['t']>=219 and (x['event'] in ('wait','skip','skill','retreat') or x['event']=='death' and x['name'] in b.load or x['event']=='kill' and x['t']<248.6)])
    results=[]
    for tile in [None,[3,0],[3,1],[8,3],[5,3]]:
        v=dict(q,events=[dict(e,pos=tile) if e['t']==285.6 else e for e in q['events'] if e['t']<=290 and (e['t']!=285.6 or tile)])
        d=fork34(b,v,290)
        end=d if d.t<290 else fork34(d,v,320)
        print(tile,d.t,d.kills,d.dp,end.t,end.errors[:1],end.leaks[:1])
        results.append(dict(tile=tile,t=d.t,kills=d.kills,errors=d.errors,leaks=end.leaks,until=end.t,actions=[x for x in d.actions if x['action']['t']>=219],log=[x for x in d.log if x['t']>=219 and x['event'] in ('skill','wait','kill','death','income','coin','retreat','skip')]))
    (OUT/('verify1704.json' if asc==258.6 else 'verify2641704.json')).write_text(json.dumps(results,ensure_ascii=False,indent=1),encoding='utf8')
if __name__=='__main__':
    check(258.6)
    check(264)
