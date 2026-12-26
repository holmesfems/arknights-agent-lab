"""Append optional 7-DP towers to a fixed plan. Preserve earlier input traces."""
from collections import Counter
from plan import HERE,load,write,scenarios
from predict import RAI,HOS

def compare(ms,steps,when,gate):
    def evaluate(plan):
        results=[]
        for m in ms:
            r=m.run(plan,True)
            count=Counter(a[1] for a in r['events'])
            results.append((int(r['reason']!='resolved'),r['loss'],
                            sum(k in m.units and not m.units[k].get('summon') for _,k,_ in r['deaths']),
                            count['derived'],count['explode'],r['sec']))
        return tuple(sum(xs) for xs in zip(*results)),results
    rank,rs=evaluate(steps)
    tests=[dict(steps=steps,key=rank,results=rs)]
    for i,t in enumerate(when,1):
        name='サントラ'+str(i)
        candidates=[]
        for p,d in ms[0].options[name]:
            if any(tuple(s[2])==p for s in steps):continue
            seq=steps+[[t,name,p,d]]
            q,values=evaluate(seq)
            candidates.append((q,values,seq))
        if not candidates:break
        k,values,seq=min(candidates)
        tests.append(dict(steps=seq,key=k,results=values))
        if k>=rank:break
        steps,rank=seq,k
    return dict(tests=tests,steps=steps,events=ms[gate].run(steps,True)['events'])

def add_tokens(conf):
    conf['towers']=3
    conf['squad']=[*conf['squad'],*(f'サントラ{i}' for i in range(1,4))]

def main():
    conf=load(HERE/'n17.json')
    conf.update(wait_skill={HOS:65},garrison=['trap_097_hstone'],seconds=440)
    add_tokens(conf)
    s=load(HERE/'b07fence.json')['best']['steps']
    r=compare(scenarios(conf,'ro5_n_4_2'),s,[93.6,100.6,107.6],2)
    print([(x['steps'][-1],x['key']) for x in r['tests']])
    print([x for x in r['events'] if x[1] in ('skill','burn','death')])
    write(HERE/'b07tower.json',r)

if __name__=='__main__':main()
