from cost117 import *
def check(job):
    tag,t=job
    plan,skip=CASES[tag]
    p=shifted(plan,78,t)
    b=replay(p['seed'],p,skip,watch=True)
    if b.run(500,pause=294.3)!=b:return [tag,t,b.t,b.kills,None,None,None]
    dp=b.dp
    result=report(b)
    auto=next(x.get('auto') for x in b.checks if x['t']==t)
    return [tag,t,result[0],b.kills,auto,dp,b.cost_watch.total if result[2]=='VICTORY' and result[3] else None]
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=list(pool.map(check,[(tag,t) for tag in CASES for t in (285.6,285.8,285.9,286,286.03,286.0666667,286.1,286.2,286.4,286.6,287,287.2)]))
    (HERE/'saving117.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    for r in rows:print(r)
