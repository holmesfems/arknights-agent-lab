"""Test stamp-safe replacements in formerly winning archived streams."""
from wait_stone import HERE,Model,json,ProcessPoolExecutor,Counter

def batch(seed):
    p=json.loads((HERE/f'policy_{seed}.json').read_text('utf8'))
    b=Model(p)
    if b.run(500,pause=160)!=b:return []
    out=[]
    for pos in ((3,1),(3,0),(4,0),(5,1),(6,0),(7,1),(6,2),(8,0),(1,2),(2,3),(3,3),(4,3),(5,2),(1,0),(0,2)):
        a=[dict(e,pos=list(pos)) if e['t']==160.5 else e for e in p['events']]
        c=b.fork(dict(p,events=a))
        c.run(500,pause=254)
        for late in (255,260.4):
            d=c
            if not c.errors and not c.leaks:
                q=dict(p,events=[dict(e,t=late) if e['t']==255 else e for e in a])
                d=c.fork(q)
                d.run(500)
                if d.kills==57:
                    check=Model(q)
                    assert check.run(500)['outcome']=='VICTORY'
                    (HERE/f'retro_{seed}_{pos[0]}{pos[1]}_{late}.json').write_text(json.dumps(q,ensure_ascii=False,indent=2),'utf8')
            out.append((seed,pos,late,d.t,d.kills,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok'))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,[1791,1799,1825,1870,1941,1950]),[])
    (HERE/'retro102.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(sorted(data,key=lambda r:r[4],reverse=True)[:10])
