"""Check first Magallan timing against attack diversion from the top-right ridge."""
from phase91 import plan91, T, HERE, ProcessPoolExecutor, Counter, json
from ridge8_bends import Bends
from wait_stone import WaitStone

def batch(seed):
    out=[]
    for mode in ('base','early','grid'):
        a=plan91(29.87)
        assert a[21]['name']=='マゼラン'
        cfg=dict(ines_s2_dp='launch',ines_s2_windup_f=9)
        if mode!='base':cfg.update(nerve_splash=1.3,trago_s3_impact_f=1)
        cls=WaitStone if mode=='base' else Bends
        b=cls(dict(T,events=a,seed=seed,model=cfg))
        if mode=='grid':b.early=0
        assert b.run(500,pause=71)==b
        for m in (73.5,74,74.5,75,75.5,75.96,76.5):
            q=[dict(e,t=m) if i==21 else e for i,e in enumerate(a)]
            c=b.fork(dict(b.plan,events=q))
            c.run(500,pause=100)
            e=c.enemies.get(8,{})
            hits=[r['t'] for r in c.log if r['event']=='hit' and r.get('source')=='トラゴーディア'
                  and r.get('target')==8 and r['kind']=='arts' and r['t']>87]
            out.append([seed,mode,m,round(c.t,2),c.errors[0]['reason'] if c.errors else None,
                        round(e.get('hp',0)),round(e.get('nerve',0)),hits])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3100,3112)),[])
    (HERE/'priority92.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for mode,m in sorted(set((r[1],r[2]) for r in data)):
        g=[r for r in data if r[1:3]==[mode,m] and r[3]>99.8]
        print(mode,m,len(g),sum(not r[5] for r in g),Counter(len(r[7]) for r in g))
