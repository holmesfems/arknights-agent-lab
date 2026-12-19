from bend118 import *
def scan(t):
    b=replay(3305);b.run(500,pause=230)
    c=edit(b,{230.8:(230.8,(3,2)),245:(244,None)})
    c.run(500,pause=234.8)
    data=[]
    for x in range(10):
        for y in range(6):
            h=edit(c,{235:(t,(x,y)),239.2:(t+4.1,(0,2))})
            h.run(500,pause=248)
            if h.errors or h.leaks:continue
            data.append([t,x,y,h.kills,[(e['name'],e['t']) for e in h.deaths if e['t']>242 and '@' not in e['name']],[(i,e['hp']) for i,e in h.enemies.items() if i in (43,44) and e['hp']>0]])
    return data
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,[234.9,235.2,235.5,236,236.5,237,237.5,238]),[])
    (HERE/'wing118.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(len(data),sorted(data,key=lambda x:(len(x[4]),len(x[5]),-x[3]))[:6])
