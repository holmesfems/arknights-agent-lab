"""Check DP, air route and coin timing through the middle third, 30 Hz."""
from bait30 import *
def p31(*,kc=167.26,sa=150.32,ex=186.17,**kw):
    return bait30(**dict(dict(kc=kc,silver=sa,exit2=ex),**kw))
def cond31(v):
    k,ct,m,pos,hold,seed=v
    return dict(kt=k,ct=ct,m=m,a=m+1.64,four=pos,hold=hold,ee=140.99,exit3=140.96,
                late=max(169.39,k+64.66),c4=max(171.89,ct+43.92))
def summary31(b,v):
    r=outcome23(b,v)
    r.update(steal=[(l['id'],l['t'],l['pos'])for l in b.stage.events if l['op']=='steal'and l['t']>185],
       cats=[(l['t'],l['targets'])for l in b.log if l['event']=='trigger_cat'and l['t']>169],
       enddp=b.dp,stuck=b.errors[0]['t'] if b.errors else 0)
    return r
def calc31(v):
    return summary31(sim16(p31(**cond31(v)),v[-1],310,Corner27),v)
def rank31(r):
    return r['t']>240,not r['e'],r['t'],r['k']
if __name__=='__main__':
    jobs=list(product([104.7,105.48],[127.42,127.83],[132.58,133.17],[(7,0),(6,0),(7,1)],[136.36],range(16)))
    random.Random(31).shuffle(jobs)
    rows=[]
    with ProcessPoolExecutor(6)as pool:
        for r in pool.map(calc31,jobs,chunksize=2):
            rows.append(r)
            if not len(rows)%80:save('v8_steal31',rows)
    save('v8_steal31',rows)
    print(len(rows),Counter(int(l['t']//10) for l in rows),Counter(str(l['e']) for l in rows))
    print(max(rows,key=rank31))
    print(max(rows,key=lambda r:r['t']))
