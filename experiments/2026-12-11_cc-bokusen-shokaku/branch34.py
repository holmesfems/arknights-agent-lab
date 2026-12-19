"""Clone a simulated 30 Hz tick to test multiple continuations of one opening.
The model has stage closures bound to this particular battle. Recreate them
through __init__, then copy the state and its linked enemy/unit references.
"""
from bind33 import *
from lure32 import p32,variants,inputs32
from copy import deepcopy
def fork34(b,p,until,change=None):
    assert not (b.errors or b.leaks or b.victory())
    source=dict(p,seed=b.plan['seed'])
    cut=b.t
    dst=type(b)(source)
    def past(plan):return [a for a in plan['events'] if a['t']<=cut]
    assert past(dst.plan)==past(b.plan)
    assert {k:v for k,v in b.plan.items()if k!='events'}=={k:v for k,v in dst.plan.items()if k!='events'}
    memo={id(b):dst,id(b.stage):dst.stage,id(b.plan):dst.plan}
    for obj,other in [(b,dst),(b.stage,dst.stage)]:
        for k,v in vars(obj).items():
            if callable(v):
                assert k in vars(other) and callable(getattr(other,k))
                continue
            if k in ('frames','log','actions') and obj is b:setattr(other,k,list(v))
            else:setattr(other,k,deepcopy(v,memo))
    if change:change(dst)
    dst.run(until,[],30,resume=True)
    return dst
def same34(b,c):
    assert (b.t,b.dp,b.kills,b.leaks,b.errors,b.deaths)==(c.t,c.dp,c.kills,c.leaks,c.errors,c.deaths)
    for a,d in [(b.log,c.log),(b.stage.events,c.stage.events),(b.actions,c.actions)]:
        assert a==d,(len(a),len(d),next(((i,x,y)for i,(x,y) in enumerate(zip(a,d)) if x!=y),None))
    assert b.rng.getstate()==c.rng.getstate()
    assert b.frames[-1]==c.frames[-1]
def hist34(b):
    return round(b.t,2),b.kills,b.dp,b.errors[:1],b.leaks[:1],[(l['name'],round(l['t'],2))for l in b.deaths]
v34=[105.48,127.42,132.58,(7,0),136.36,5]
if __name__=='__main__':
    for p,seed,times,stop in [(jp33(30),0,(140,153),184),(p32(v34,**variants[2]),5,(139,161,202,219,237),300)]:
        b=sim16(p,seed,stop,Corner27)
        a=sim16(p,seed,times[0],Corner27)
        for t in times[1:]+(stop,):
            a=fork34(a,p,t)
        same34(b,a)
        print('match',hist34(a))
