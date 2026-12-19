"""Recheck the paired air study after enabling sequential S3 recall."""
from functools import partial
from air_probe import simulate, SEEDS, ProcessPoolExecutor, OUT, r6, Counter
if __name__=='__main__':
    tasks=[(k,s,m,f) for k in (17,27,50) for s in (50002,*SEEDS)
           for m,f in ((0,9),(.02,39))]
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(partial(simulate,recall_chain=True),tasks))
    r6.save(OUT/'recall_check.json',rows,True)
    for k in (17,27,50):
        for m in (0,.02):
            rs=[r for r in rows if r['k']==k and r['margin']==m]
            print(k,m,Counter(r['outcome'] for r in rs),Counter(r['kills'][0][1] for r in rs),
                  sum(bool(r['leak']) and r['leak'][0]['id']==64 for r in rs))
