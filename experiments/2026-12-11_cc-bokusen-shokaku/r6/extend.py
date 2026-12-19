"""Check if later stones can bridge the remaining gap to Mantra S3."""
from search import *
if __name__=='__main__':
    trials=[]
    for name in ('branch0','north'):
        p=read(HERE/'plans'/f'{name}.json')
        base=snapshot(p,166,210)
        for pos,wait in product([(7,0),(3,3),(3,1),(3,2),(6,1),(4,2),(4,3)],(4.1,4.3,4.6)):
            q=deepcopy(p)
            t=round(q['events'][-1]['t']+wait,5)
            q['events'].append(dict(t=t,value='Stone',op='device',pos=list(pos),cost=2))
            b=base.fork(q)
            r=evaluate(b,210,gate=170)
            trials.append(dict(src=name,t=t,pos=pos,trial=r))
    save('extension.json',trials)
    print([(n,max((x['trial']['through'],x['pos']) for x in trials if x['trial']['actions'] and x['src']==n)) for n in ('branch0','north')])

