from end113 import *
def bait(t,p,r):
    q=plan113((3,0),(3,2),[(t+18.1,p),(t+36.2,r)])
    return sorted([dict(e,t=t) if e['t']==206 else e for e in q],key=lambda e:e['t'])
def batch(t):
    b=cross(central(3195),bait(t,(7,1),(7,2)),'base')
    b.run(500,pause=t+18)
    if b.errors or b.leaks:return [[t,b.t,b.errors,b.leaks]]
    out=[]
    for p in [(7,1),(7,0),(7,2),(6,1)]:
        for r in [(7,0),(7,1),(7,2),(6,1)]:
            d=b.fork(dict(b.plan,events=bait(t,p,r)));d.run(500,pause=282)
            out.append([(t,p,r),d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
             [(x['id'],round(x['t'],2),x['target']) for x in d.log if x['event']=='coin' and x['t']>240]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,[198.85,199,199.3,199.6,200,201,202,203,204]),[])
    (HERE/'bait113.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(sorted(data,key=lambda x:(-x[1],-str(x[3]).count('ドローン')))[:4])
    print(Counter(str(r[2]) for r in data))
