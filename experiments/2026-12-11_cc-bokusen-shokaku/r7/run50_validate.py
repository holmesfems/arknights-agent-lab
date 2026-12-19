from run50_coin import CASES,CoinTrial,squad,r6,DEST,ProcessPoolExecutor
from run50 import SOURCE
from collections import Counter
from statistics import mean

def verify(seed):
    wait,wind,hold,period,flight,mode=CASES['hold']
    b=CoinTrial(dict(squad.inputs(),seed=seed))
    b.wait,b.hold,b.mode,b.fish_cost=wait,hold,mode,2
    b.cfg.update(coin_windup=wind,coin_interval=period,coin_projectile=flight)
    obs={x[0]:x[2:] for x in r6.read(SOURCE/'observed.json')['observations']}
    r=b.run(330,list(obs))
    matched=[(obs[f['t']],[f['kills'],int(f['dp']),f['slots']]) for f in r['frames'] if f['t'] in obs]
    strict=r['outcome']=='VICTORY' and b.done==71 and not b.errors and not b.leaks and b.kills==57 and b.life==1
    if strict:
        assert sum(x['event']=='kill' and x['id']<len(squad.DATA['spawns']) for x in b.log)==57
    return dict(seed=seed,strict=strict,status=r['outcome'],done=b.done,kills=b.kills,life=b.life,t=b.t,
                n=len(matched),mae=[round(mean(abs(x[i]-y[i]) for x,y in matched),3) for i in range(3)],
                first=b.errors[:1] or b.leaks[:1],success171=any(x['event']=='skill' and x['name']==squad.TRAG
                and x['t']==171.58 for x in b.log),
                coins=[x for x in b.log if x['event']=='coin'] if strict else [])
if __name__=='__main__':
    reference=[r for r in r6.read(DEST/'coins.json') if r['case']=='hold' and r['outcome']=='VICTORY']
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(verify,[r['seed'] for r in reference]+list(range(50000,50032))))
    assert all(r['strict'] and r['t']==src['t'] for src,r in zip(reference,rows))
    fresh=rows[len(reference):]
    print(Counter(x['status'] for x in fresh),sum(x['success171'] for x in fresh))
    print([(x['seed'],x['t'],x['mae']) for x in rows if x['strict']])
    r6.save(DEST/'validate.json',rows,True)

