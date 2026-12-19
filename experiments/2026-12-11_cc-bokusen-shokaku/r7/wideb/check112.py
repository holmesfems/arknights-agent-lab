from fixed110 import *
def live112(t=166.5):
    return stones(variation(185,190.8),[(t,(3,3)),(208.8,(9,5)),(218.2,(9,5)),(222.4,(3,1))])
def batch(seed):
    c=central(seed)
    if not c:return []
    out=[]
    for mode in ('base','single'):
        b=cross(c,live112(),mode)
        if b.run(500,pause=164)!=b:continue
        for t in (164.2,165.2,165.8,166.5,167.1):
            d=b.fork(dict(b.plan,events=live112(t)))
            d.run(500,pause=245)
            x=next(e for e in d.checks if e['t']>=164)
            out.append([seed,(mode,t),d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',d.kills,x.get('auto')])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3164,3180)),[])
    (HERE/'check112.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for k in sorted(set(r[1] for r in data)):
        g=[r for r in data if r[1]==k and r[5]==(3,2)]
        print(k,len(g),[sum(x[2]>t for x in g) for t in (175,185,210,230)],Counter(x[3] for x in g).most_common(2))
