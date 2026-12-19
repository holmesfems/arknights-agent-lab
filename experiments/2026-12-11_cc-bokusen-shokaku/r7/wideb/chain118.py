from bend118 import *
def scan(seed):
    b=replay(seed)
    if not b or b.leaks or b.errors:return []
    if b.run(500,pause=180.75)!=b:return []
    out=[]
    for j in range(1808,1881):
        t=j/10
        h=edit(b,{182.5:(t,None),262.7:(t+80.2,None)})
        h.run(500,pause=226.6)
        if h.errors or h.leaks:continue
        hp=round(h.enemies[39]['hp']) if 39 in h.enemies else 0
        out.append([seed,t,hp]+report(h))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,[3305,3315,3341,3394,3185,3301,3303,3307]),[])
    (HERE/'chain118.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter(x[5] for x in data),Counter(x[0] for x in data if x[2]<=0))
    print(sorted(data,key=lambda r:(-r[4],-r[3]))[:8])
