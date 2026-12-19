from odds7 import *
def one(z):
    mode,pot,borrow,seed=z
    rng=random.Random(seed)
    rolls=rng.choices(list(probs),weights=list(probs.values()),k=5)
    p=script(mode)
    b=sim(p,pot=pot,video=mode=='reference',borrow=borrow,rolls=rolls,seed=seed)
    return dict(seed=seed,rolls=rolls,accepted=len(b.actions),t=b.t,k=b.kills,err=b.errors,leak=b.leaks,dead=b.deaths)
if __name__=='__main__':
    results=[]
    with ProcessPoolExecutor(max_workers=6) as pool:
        for case in [('reference',6,False),('adjust',6,False),('adjust',4,False),('adjust',6,True)]:
            rows=list(pool.map(one,[(*case,seed) for seed in range(7300,7400)],chunksize=3))
            results.append(dict(case=case,rows=rows))
            print(case,Counter((r['accepted'],r['k']) for r in rows),flush=True)
            Path('hold7.json').write_text(json.dumps(results,ensure_ascii=False),encoding='utf8')
