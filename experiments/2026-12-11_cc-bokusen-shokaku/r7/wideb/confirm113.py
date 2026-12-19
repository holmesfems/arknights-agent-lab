from search112 import *
def batch(seed):
    c=central(seed)
    if not c:return []
    out=[]
    for mode in ('base','single'):
        b=cross(c,live112(),mode)
        if b.run(500,pause=174)!=b or b.checks[-1]['t']!=166.5:continue
        for k in [(174.3,185,190.8),(175,191,191.7),(174.65,188,191.7)]:
            d=b.fork(dict(b.plan,events=times(*k)));d.run(500,pause=245)
            out.append([seed,(mode,*k),d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',d.kills,None])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3180,3204)),[])
    (HERE/'confirm113.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    report(data)
