from run50_chain_eval import CORE
from run50_chain import *
def run(task):
    a=evaluate(task,True)
    a['aim']=[(x['t'],x['target']) for x in a.pop('shots') if 113<x['t']<122]
    a['fly_hits']=[(x['t'],x['target']) for x in a.pop('log') if x['event']=='hit'
                   and x['target'] in (20,21,23) and x['kind']=='element']
    a.pop('jumps')
    return a
if __name__=='__main__':
    configs=[(),CORE,tuple(SPEC),tuple(SPEC)+('direct',),tuple(SPEC)+('gain',),tuple(SPEC)+('gain','direct')]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(run,[(f,16,'floor',d) for f in configs for d in range(-3,4)]))
    r6.save(DEST/'chain_timing.json',rows,True)
    for x in rows:
        if not x['offset']:print(x['flags'],x['fly'],x['fish'],x['slows'],x['kills'])

