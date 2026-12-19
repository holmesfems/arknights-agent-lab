"""Two more casts after A13, with a common timing offset and an early-withdrawal control."""
from search import *
from robust import check
if __name__=="__main__":
    p=read(HERE/'inputs/G3A13.json')
    save('plans/observed13.json',p)
    for t in (160.6,164.8):
        p['events'].append(dict(t=t,op='device',pos=[7,0],cost=2,value='Stone'))
    save('plans/north.json',p,True)
    early=deepcopy(p)
    # Withdraw just after the last logged skill request instead of 122.54.
    retire=next(a for a in early['events'] if a['op']=='retreat' and a['name']=='イネス')
    retire['t']=119.66
    early['events'].sort(key=lambda a:a['t'])
    save('plans/early.json',early,True)
    for name,q in [('north',p),('early',early)]:
        b=Model(q)
        res=evaluate(b,210,gate=165)
        print(name,res,flush=True)
        if res['through']>160:
            s=sweep(q,[-2+len(q['events']),len(q['events'])-1],15,210,165)
            save('sweeps/'+name+'.json',s)
            print(s['stats']['actions'],flush=True)
        check(name)

