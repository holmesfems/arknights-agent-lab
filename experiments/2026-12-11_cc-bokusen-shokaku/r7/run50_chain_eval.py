from run50_chain import *
CORE=('nearest','outside','flush')

def full_run(task):
    return evaluate(task,full=True)

if __name__=='__main__':
    cases={'base':(), 'short':CORE, 'short_delay':CORE+('delay',), 'all':tuple(SPEC)}
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(full_run,[(f,s,m,0) for f in (CORE,tuple(SPEC)) for m in ('floor','deployment') for s in SEEDS]))
    r6.save(DEST/'chain_full.json',rows,True)
    for f in (CORE,tuple(SPEC)):
        for mode in ('floor','deployment'):
            g=[r for r in rows if r['flags']==f and r['mode']==mode]
            print(f,mode,Counter((r['outcome'],round(r['stop'],2),r['total']) for r in g))
    cases.update(death=('nearest','outside','death'),exit=('nearest','outside','exit'),
                 reaim=('retarget',),short_reaim=CORE+('retarget',),all_reaim=tuple(SPEC)+('retarget',))
    for k,flags in cases.items():
        r6.save(DEST/('chain_'+k+'.json'),evaluate((flags,16,'floor',0),True),True)

