"""Known plans under paired deterministic stresses. Not win probabilities."""
from search import *
CASES={
 'base':{},'r5':dict(variant='r5'),'tile':dict(shape='tile'),'radius':dict(shape='radius'),
 'reverse':dict(reverse=True),'late7':dict(delay=7),'late8':dict(delay=8),
 'link11':dict(link=11),'link13':dict(link=13),'flight':dict(writer=12),
 'early':dict(dt=-3),'late':dict(dt=3),'first0':dict(model=dict(first_interval=0)),
 'first05':dict(model=dict(first_interval=.5)),'reroute':dict(model=dict(ground_shortcuts=False)),
 'slow':dict(model=dict(line_radius=.6)),'coin':dict(model=dict(coin_windup=1.6,coin_projectile=.2)),
 'mix':dict(reverse=True,delay=8,writer=12,dt=2)}
PLANS={'bridge':'plans/bridge','north':'plans/north','early':'plans/early','central':'inputs/G3A07','bait':'inputs/G3A06','upper':'inputs/G3A09',
       'west':'inputs/G3A10','top':'pre_A13_late','branch0':'plans/branch0','branch1':'plans/branch1'}

def check(name):
    src=read(HERE/(PLANS[name]+'.json'))
    p=src.get('plan',src)
    assert len(p['loadout'])<=7
    rows={}
    for key,s in CASES.items():
        opts=s.copy()
        q=shifted(p,{i:opts.get('dt',0) for i,a in enumerate(p['events']) if a['t']>=100})
        opts.pop('dt',None)
        q.setdefault('model',{}).update(opts.pop('model',{}))
        b=Model(q,**opts)
        row=evaluate(b,210,gate=160)
        row['reach160']=row['through']>=160 and (not row['leak'] or row['leak']['t']>160) and not any(e['t']<=160 for e in b.errors)
        rows[key]=row
    times=[r['leak']['t'] for r in rows.values() if r['leak']]
    score={k:sum(bool(x[k]) for x in rows.values()) for k in ('actions','reach160','no_leak','win')}
    # Same two early actions for every plan, timestamp tolerance in logic frames.
    ids=[i for i,a in enumerate(p['events']) if a['t']>=100][:2]
    scan=sweep(p,ids,15,120,120)
    summary=dict(**score,n=len(rows),earliest=min(times,default=None),invalid=sum(r['status']=='INVALID' for r in rows.values()),
                 window=scan['stats']['gate'],conditions=rows)
    save('robust/'+name+'.json',summary)
    print(name,score,summary['earliest'],summary['invalid'],summary['window']['center'],flush=True)
if __name__=='__main__':
    for name in sys.argv[1:] or PLANS:check(name)

