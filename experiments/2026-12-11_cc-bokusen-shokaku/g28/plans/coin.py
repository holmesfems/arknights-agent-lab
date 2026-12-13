"""Measure effective decoying separately from command acceptance."""
import study as s
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
def run(i):
    p=s.jitter(s.read(s.HERE/'decoy.json'),.2,0,9100+i)
    p['seed']=7100+i
    r=s.engine.simulate(p,210)
    launch=[e for e in r['log'] if e['event']=='coin' and e['target']=='バグパイプ' and e['t']>140]
    gone=[e for e in r['log'] if e['event'] in ('retreat','death') and e['name']=='バグパイプ' and e['t']>140]
    assert len(gone)==1
    ok=bool(launch and launch[0]['t']<gone[0]['t']<launch[0]['due'] and gone[0]['event']=='retreat')
    return dict(i=i,valid=r['valid'],launch=launch,gone=gone,intercept=ok,defense=(r.get('metrics') or {}).get('defense'))
if __name__=='__main__':
    with ProcessPoolExecutor(4,initializer=s.setup,initargs=('R',)) as pool:
        rows=list(pool.map(run,range(64),chunksize=4))
    base=[r for r in s.read(s.HERE/'R_decoy.json')['rows'] if r['cond']=='pm0.2']
    for a,b in zip(rows,base,strict=True):
        assert all(a[k]==b[k] for k in ('i','valid','defense'))
    print(Counter((r['valid'],r['intercept']) for r in rows))
    s.save('coin.json',rows)
