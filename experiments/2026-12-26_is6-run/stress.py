"""Recompute the damage sensitivity from the first live revision (second battle)."""
from plan import *


def variations():
    conf = load(HERE/'b02.json')
    sid = conf['candidates'][0]
    base = [(a,k,tuple(p),f) for a,k,p,f in load(HERE/'b02/report.json')[sid]['steps']]
    outcomes=[]
    for scale in (.4,.45,.55,.7,1):
        conf.update(choices={'te2':'EMPTY'},off=[[6,1]],power=scale)
        b=scenarios(conf,sid)[0]
        for x in [None,6,5,3]:
            plus=[] if x is None else [(67,TEX,(5,3),'down'),(67,CAST,(3,5),'right'),(80,DEF,(x,6),'right')]
            r=b.run(base+plus,True)
            outcomes.append(dict(power=scale,extra=plus,loss=r['loss'],dead=r['deaths'],stop=r['reason'],
                                 kills67=sum(a[1]=='kill' and a[0]<67 for a in r['events'])))
    return outcomes


if __name__=='__main__':
    write(HERE/'b02/stress.json',variations())
