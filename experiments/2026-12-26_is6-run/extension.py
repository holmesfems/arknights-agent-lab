"""Search one additional operator's legal placements after a fixed prefix."""
from plan import *
from predict import HOS, RAI
from collections import Counter

def extend(source,sid,operator,prefix,delays,target,**extra):
    z=load(HERE/(source+'.json'))
    z.update(extra)
    z['wait_skill']=delays
    base=load(HERE/source/'report.json')[sid]['steps']
    ms=scenarios(z,sid)
    options=[]
    def consider(steps):
        scores=[]
        for m in ms:
            res=m.run(steps,True)
            cnt=Counter(v[1] for v in res['events'])
            scores.append([int(res['reason']!='resolved'),res['loss'],sum(x[1] in m.units for x in res['deaths']),cnt['explode'],cnt['derived'],res['sec']])
        rank=tuple(sum(q) for q in zip(*scores))
        options.append(dict(rank=rank,results=scores,steps=steps))
    consider(base)
    for p,d in ms[0].options[operator]:
        if any(list(p)==r[2] for r in base):continue
        for idx in range(prefix,len(base)+1):
            seq=base.copy()
            seq.insert(idx,[0,operator,p,d])
            paid=0
            steps=[]
            for _,name,pos,face in seq:
                paid+=ms[0].units[name]['cost']
                when=max(1,round((paid-ms[0].dp0)/ms[0].rate+.6,2))
                steps.append([when,name,pos,face])
            consider(steps)
    best=min(options,key=lambda r:r['rank'])
    print(options[0]['results'],best)
    write(HERE/target,dict(delays=delays,tried=len(options),original=options[0],best=best,
          events=ms[-1].run(best['steps'],True)['events']))

if __name__=='__main__':
    extend('n17','ro5_n_4_2',RAI,2,{HOS:65},'b07change.json')
    extend('n17','ro5_n_4_2',RAI,2,{HOS:65},'b07fence.json',garrison=['trap_097_hstone'],seconds=440)
