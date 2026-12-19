from check8 import *
def probe(x):
    name,t,f,tile=x
    p=ref() if name=='video' else hand()
    p['events'][18]['t']=t
    class Variant(Lure):
        boom_frames=f
        trigger_tile=tile
    b=replay8(p,model=Variant,end=46)
    def event(k):return next((r['t'] for r in b.log if r['event']==k),None)
    hits=Counter(i for l in b.log if l['event']=='cat_pulse' for i in l['targets'])
    return dict(team=name,t=t,delay=f,tile=tile,contact=event('cat_arrival'),boom=event('trigger_cat'),hits=[hits[j] for j in range(3)],k=b.kills,errors=b.errors)
if __name__=='__main__':
    jobs=itertools.product(('video','jp'),(34.03,34.1,34.17,34.33,34.6),(0,3,43,46),(False,True))
    with ProcessPoolExecutor(5) as pool:rows=list(pool.map(probe,jobs,chunksize=3))
    save('cat8_timing',rows)
    for v in rows:
        if v['team']=='video' and v['t'] in (34.1,34.33): print(v['t'],v['delay'],v['tile'],v['contact'],v['boom'],v['hits'],v['k'])
