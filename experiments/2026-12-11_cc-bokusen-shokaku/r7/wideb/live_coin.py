"""Can delaying the second magallan pulse recover the 11 DP bait window?"""
from live_center import *
from dp_panel import WaitStone
def batch(job):
    k,dr=job
    p=chart(k,closure=140.86)
    a=[dict(e,pos=list(dr)) if e['t']==107.96 and e['op']=='device' else e for e in p['events']]
    b=WaitStone(start(dict(T,events=a),1791,'launch').plan);b.interval_f=9
    if b.run(500,pause=144)!=b:return []
    out=[]
    for mag in (144,145,146,147.5,149):
        for bag in (154.9,155.5,156.2,157):
            a=chart(k,bag=bag,closure=140.86)['events']
            a=[dict(e,t=mag) if e['t']==145 else dict(e,pos=list(dr)) if e['t']==107.96 and e['op']=='device' else e for e in a]
            c=b.fork(dict(b.plan,events=a))
            c.run(500,pause=181)
            shots=[(r['t'],r['target']) for r in c.log if r['event']=='coin' and r['id']==31]
            out.append([k,dr,mag,bag,c.t,c.kills,shots,c.errors[:1] or c.leaks[:1]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(5) as pool:
        data=sum(pool.map(batch,[(k,q) for k in (59,60,62,64) for q in ((5,0),(6,0),(6,1),(7,0))]),[])
    print(len(data),sum(r[4]>180 for r in data),sorted(data,key=lambda r:-r[4])[:2])
    (HERE/'live_coin.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
