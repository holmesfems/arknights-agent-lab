from bend118 import *
def scan(seed):
    b=replay(seed)
    if b.run(500,pause=188)!=b:return []
    out=[]
    for t in (188.1,189,190,191,192,192.2):
        for p in ((9,3),(9,4),(9,5),(8,3),(8,4),(8,5)):
            for q in ((9,3),(9,5),(9,4)):
                h=edit(b,{192:(t,p),196.1:(196.3,q)})
                h.run(500,pause=226.6)
                if h.errors or h.leaks:continue
                out.append([seed,t,p,q,[(i,round(h.enemies[i]['hp'])) for i in (42,43,44) if i in h.enemies],round(h.enemies[39]['hp']) if 39 in h.enemies else 0])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,[3305,3315,3341,3394]),[])
    (HERE/'flock118.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(len(data),Counter(tuple(x[1] for x in r[4]) for r in data))
    print(sorted(data,key=lambda x:sum(y[1] for y in x[4]))[:4])
