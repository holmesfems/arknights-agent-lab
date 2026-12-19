"""A91. Test the short window between the cage expiry and the next DP tick."""
from fast_cage import plan86, start, T, HERE, branch, trial, TIMES, ProcessPoolExecutor, Counter, json

def plan91(first=29.76,mountain=89.9):
    events=plan86(first,100.05,170.4,110.25)
    for e in events:
        if e.get('value')=='Highland':e['t']=mountain
        if e.get('name')=='マゼラン' and 140<e['t']<150:e['t']=143.5
        if e['t']==157.4:e['t']=159
        if e['t']==160.5:e['t']=159.6
    return events

def sim(seed,first,mountain):
    a=plan91(first,mountain)
    b=start(dict(T,events=a),seed,'launch')
    def result(c):
        return [seed,first,mountain,round(c.t,3),c.kills,
                c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok',
                [round(x['t'],3) for x in c.log if x['event']=='stone' and x['t']>158]]
    if b.run(500,pause=104.811)!=b:return result(b)
    b.rec.phase=461
    if b.run(500,pause=139)!=b:return result(b)
    b=branch(b,21,False)
    if b.run(500,pause=147)!=b:return result(b)
    c=trial(b,*TIMES[79],3.97,.6,0,.18,1.13,resume=True,return_failure=True)
    if c is None:return [seed,first,mountain,150.55,None,"no coin",[]]
    if c.errors or c.leaks:return result(c)
    c.shape='tile'
    if c.run(500,pause=176)==c:
        c.shape='base'
        c.run(500,pause=250)
    return result(c)

def batch(seed):
    return [sim(seed,t,m) for t,m in [(29.76,89.9),(29.76,90.1),(29.9,89.9)]]

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3100,3124)),[])
    (HERE/'phase91.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for k in sorted(set(tuple(r[1:3]) for r in data)):
        g=[r for r in data if tuple(r[1:3])==k]
        print(k,[sum(r[3]>t for r in g) for t in (100,140,160,175,200,220,249)],Counter(r[5] for r in g))
