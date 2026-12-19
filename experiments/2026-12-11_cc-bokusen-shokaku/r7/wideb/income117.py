from audit117 import *
def revised(t,pos=(9,3)):
    a=[dict(x,t=round(t+(i-15)*4.05,2),pos=list(pos) if i==16 else x['pos']) if i in (15,16) else x for i,x in enumerate(P['events'])]
    return dict(P,events=a)
def check(job):
    p=revised(*job)
    b=WaitStone(p);b.interval_f=9;b.shape='tile'
    b.run(500,pause=104.811)
    if b.t<104:return [job,b.t,b.dp,b.rec.phase]
    return [job,b.t,b.dp,b.rec.phase,report(replay(3185,p,('dp','late')))]
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=list(pool.map(check,[(t/100,p) for t in range(3780,4001,5) for p in ((9,3),(9,5),(9,4))]))
    (HERE/'income117.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter(r[-1][2] if len(r)==5 else 'early' for r in data))
    print(sorted([x for x in data if len(x)==5],key=lambda x:-x[-1][0])[:6])
