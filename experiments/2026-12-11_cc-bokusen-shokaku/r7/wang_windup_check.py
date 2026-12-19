"""Compare full replays at 15F and 18F with the same seeds and later timing."""
from wang_sweep import run,SEEDS,ProcessPoolExecutor,product,DEST,r6,Counter

if __name__=='__main__':
    tasks=[(period,19,seed,wind) for period,wind,seed in product((51,52,53),(15,18),(50002,*SEEDS))]
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(run,tasks))
    r6.save(DEST/'wang_windup_check.json',rows,True)
    for i in range(0,len(rows),25):
        g=rows[i:i+25]
        print(tasks[i],Counter(x['outcome'] for x in g),[x['seed'] for x in g if x['win']],g[0]['stop'],g[0]['displacement'])
