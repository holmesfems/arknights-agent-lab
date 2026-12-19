"""Find a frame-exact opening affordable under both S2 payment rules."""
from frame_panel import P
from frame_panel import Model,ProcessPoolExecutor,json,HERE,Counter
def plan(ines,man,knife,second):
    changes={81:ines,85.4666667:man,87.1333333:knife,88.3:knife+35,108.5:second,109.6666667:second+35,109.8:second+39,109.9333333:second+43}
    changes[94.5]=max(2835,man+271)
    a=[dict(e,t=round(changes[e['t']]/30,7)) if e['t'] in changes else e for e in P['events']]
    return dict(P,events=sorted(a,key=lambda e:e['t']))
def start(p,s,mode):
    b=Model(dict(p,seed=s,model={'ines_s2_dp':mode,'ines_s2_windup_f':9 if mode=='launch' else None}))
    return b
def batch(ines):
    b=start(P,729,'launch')
    assert b.run(500,pause=78)==b
    rows=[]
    for man in [2564,2574,2584,2594,2604,2614,2624,2634]:
        for knife in [max(2614,man+12),max(2614,man+48),man+75,man+95]:
            a=b.fork(dict(plan(ines,man,knife,3255),seed=729,model=b.plan['model']))
            if a.run(500,pause=108)!=a:continue
            for second in (3255,3300,3345,3385):
                spec=ines,man,knife,second
                c=a.fork(dict(plan(*spec),seed=729,model=b.plan['model']))
                c.run(500,pause=161)
                rows.append((spec,round(c.t,3),c.dp,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok'))
                if c.t>160:break
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(2390,2491,10)),[])
    (HERE/'dp_open.json').write_text(json.dumps(data),'utf8')
    print(len(data),Counter(r[1] for r in data),sorted(data,key=lambda r:-r[1])[:4])
