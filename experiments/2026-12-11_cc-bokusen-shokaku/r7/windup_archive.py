"""Compare archived plans with and without per-species windup."""
from windup import TickProbe, OUT, M, F, r6, ProcessPoolExecutor
from collections import Counter

def replay(path):
    p=r6.read(path)
    row={}
    for name,opt in [('base',{}),('mountain',{M:18}),('fish',{F:14}),('both',{M:18,F:14})]:
        b=TickProbe(p,enemy_windup_f=opt)
        result=b.run(210)
        row[name]=[result['outcome'],round(b.t,4),b.kills,b.done]
    return path.stem,row

if __name__=='__main__':
    paths=sorted((r6.HERE/'inputs').glob('*.json'))+[r6.HERE/'plans/bridge.json']+sorted((OUT/'inputs').glob('*.json'))
    with ProcessPoolExecutor(max_workers=4) as pool:
        data=dict(pool.map(replay,paths))
    r6.save(OUT/'windup_archive.json',data,True)
    for k in next(iter(data.values())):
        print(k,Counter(x[k][0] for x in data.values()),Counter(np for x in data.values()
               for np in [int(x[k][1]>x['base'][1])-int(x[k][1]<x['base'][1])]))
