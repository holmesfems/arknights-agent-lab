from middle109 import *
def line(t,man=185,ines=190.8):
    q=sorted([dict(e,t=161.3) if e['t']==159.6 else e for e in variation(man,ines)],key=lambda e:e['t'])
    return stones(q,[(t,(3,3)),(208.8,(9,5)),(218.2,(9,5)),(222.4,(3,1))])
def batch(seed):
    c=central(seed)
    if not c:return []
    out=[]
    for mode in ('single','base'):
        b=cross(c,line(166.1),mode)
        if b.run(500,pause=165)!=b:continue
        if not any(e['t']==161.3 for e in b.checks if e['ok']):continue
        for t in (165.6,166.1,166.6,167.1,167.6,168.1):
            q=line(t)
            d=b.fork(dict(b.plan,events=q))
            d.run(500,pause=174)
            if not any(e['t']==t and e['ok'] and e.get('auto')==(3,2) for e in d.checks):continue
            if d.leaks or d.errors:continue
            for m,i in [(185,190.8),(189,191.7)]:
                h=d.fork(dict(d.plan,events=line(t,m,i)));h.run(500,pause=248)
                out.append([seed,(mode,t,m),h.t,h.errors[0]['reason'] if h.errors else h.leaks[0]['id'] if h.leaks else 'ok',h.kills])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3140,3156)),[])
    (HERE/'fixed110.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for k in sorted(set(r[1] for r in data)):
        g=[r for r in data if r[1]==k]
        print(k,len(g),[sum(x[2]>t for x in g) for t in (185,210,230,240)],Counter(x[3] for x in g).most_common(2))
