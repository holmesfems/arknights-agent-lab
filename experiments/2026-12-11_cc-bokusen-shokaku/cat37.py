"""V8JP. Split the fifth print and compare the upper and southeast lures.
Do not infer clear probabilities from optimized seeds.
"""
from clock36 import *
def p37(v=v34,k=243.65,ms=254.95,a=267.69,t=265.32,xy=(7,0),e3=272.91,**kw):
    return p36(v,k,ms,a,c6=t,six=xy,e3=e3,**kw)
def calc37(opt):
    k,m,s=opt
    p=p37(v34,*opt)
    b=sim16(p,5,259,Corner27)
    if b.errors or b.leaks:return []
    rows=[]
    for t,xy in product((260.1,262.5,265.32,268,271.45),[(7,0),(7,1),(7,2),(7,3),(6,3),(6,0),(8,0),(9,3)]):
        v=(*opt,t,xy)
        c=fork34(b,p37(v34,*v),316)
        d=stat36(c,v)
        d.update(pull=[(l['t'],l['targets'])for l in c.log if l['event']=='trigger_cat'and l['t']>255])
        rows.append(d)
    return rows
def rank37(d):
    return not d['err'],d['t']>295,all(n!=TRAG for n,t in d['dead']),d['k'],d['t']
if __name__=='__main__':
    data=json.loads(Path('v8_clock36.json').read_text(encoding='utf8'))
    batch=[tuple(d['v'])for d in sorted(data,key=rank36,reverse=True)if d['t']>296]
    jobs=batch[:6]+batch[8:122:9]
    rows=[]
    with ProcessPoolExecutor(6)as ex:
        for out in ex.map(calc37,jobs):
            rows+=out
            if len(rows)%160==0:save('v8_cat37',rows)
    save('v8_cat37',rows)
    print(len(rows),Counter(int(r['t']//10)*10 for r in rows))
    for r in sorted(rows,key=rank37,reverse=True)[:3]:print(r)
