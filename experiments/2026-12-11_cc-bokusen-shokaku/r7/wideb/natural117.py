from audit117 import *
def base():
    a=json.loads((HERE/'ridge_order_2712.json').read_text('utf8'))['events']
    q=a[:19]+[dict(x,t=114) if x['t']==114.75 else x for x in P['events'][19:] if x['t']<340]
    q.append(dict(t=311.8,op='retreat',name='バグパイプ'))
    return dict(P,events=sorted(q,key=lambda x:x['t']))
def scan(mag):
    b=replay(3185,base(),('dp','late'))
    if b.run(500,pause=340)!=b:return []
    out=[]
    for m in (342.9,344,345,346,347,348,349,350):
        for i in (350,353,356,359):
            h=finish(b,mag,m,i)
            out.append([mag,m,i]+report(h))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,(341.7,344,346,348,350,352)),[])
    (HERE/'natural117.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    wins=[x for x in data if x[5]=='VICTORY']
    print(len(data),len(wins),wins[:3])
    if wins:
        w=min(wins,key=lambda x:x[3])
        b=replay(3185,base(),('dp','late'))
        p=finish(b,*w[:3]).plan
        print(w,report(replay(3185,p,('dp','late'))))
        (HERE/'natural_plan117.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),'utf8')
