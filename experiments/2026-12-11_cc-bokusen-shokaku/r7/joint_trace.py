"""Report-only selection of the contested cage, first coin and fish paths."""
from joint import *
def inspect(mode,profile,seed):
    b=build(50,mode,profile,seed)
    b.trace=True
    b.run(330,pause=173.1)
    state={i:e['pos'] for i,e in b.enemies.items() if i in (30,31,34)}
    r=b.run(330)
    def keep(x):
        t=x['t']
        if x['event']=='recall_hit':return True
        if 173.09<=t<174.01 and x['event'] in ('burst','block','capture','cancel','cage_heal'):return True
        if x.get('id') in (54,55) and x['event'] in ('lock','coin','aim'):return True
        if x['event']=='hit' and x['target']==squad.ASH and t>240:return True
        if x['event']=='capture' and 186<t<195:return True
        return x.get('id') in (30,31,34,36,37) and x['event'] in ('kill','burst','leak') and t>174
    return dict(mode=mode,profile=profile,seed=seed,state=state,events=[x for x in b.log if keep(x)],
                result=r['outcome'],leak=b.leaks[:1],errors=b.errors[:1])
def run(args):return inspect(*args)
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(run,[(m,p,2003) for m,p in product(MODES,('base','regular','coins','both'))]))
    r6.save(OUT/'joint_trace.json',rows,True)
