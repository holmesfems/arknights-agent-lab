"""30 Hz local BCD experiment. No allies, print, attacks, or new spawns."""
import json
from pathlib import Path
import fish_loop as lab
from fish_loop import A,B,C,D,E,X
import replay

def trial(delta, c=58, limit=3600, reverse=False):
    r=lab.board(True)
    s=r.s
    s.glyphs[A]='Fortune'
    actors=[]
    for n,(q,offset) in enumerate([(B,0),(C,c),(D,delta)],1):
        e=r.add(n,pos=q)
        s._dive(e,q,offset/30)
        actors.append(e)
    if reverse:actors.reverse()
    # All three have already dived. Use 4 seconds as the time origin.
    s.events.clear()
    for f in range(limit+1):
        t=4+f/30
        for e in actors:
            if e['_swim'] and e['_hop']>t+1e-8:continue
            s.move(e,t,1/30,1)
            if not e['hidden'] and e['pos'][1]<1.5:
                return f,s.events
    return None,s.events

def ranges(values):
    result=[]
    for v in values:
        if result and v==result[-1][1]+1:result[-1][1]=v
        else:result.append([v,v])
    return result

def sweep(c,reverse=False):
    times=[trial(i,c,reverse=reverse)[0] for i in range(120)]
    return dict(first_A=times,no_A_30s=ranges([i for i,t in enumerate(times) if t is None or t>900]),
                no_A_6s=ranges([i for i,t in enumerate(times) if t is None or t>180]))

if __name__=='__main__':
    replay.install()
    data=dict(observed=trial(1),sweeps={n:sweep(n) for n in [56,57,58,59,60]},reverse=sweep(58,True))
    print(data['observed'])
    for n,x in data['sweeps'].items():print(n,x['no_A_6s'],x['no_A_30s'])
    print('reverse',data['reverse']['no_A_30s'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(data,indent=2),'utf8')
