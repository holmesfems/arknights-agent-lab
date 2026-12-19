"""Compare stun damage, visual duration and re-block timing independently."""
from pathlib import Path
import sys,csv,json
import numpy as np
from combat import CE
from tail_audit import FORWARD
from holdout import prefix

def replay(wait=0,skip=0):
    b,_=prefix(skip,**FORWARD)
    f,op=min((f,a) for f,actions in b.actions.items() for a in actions
             if a[0]=='deploy' and a[1]['key']=='soul1')
    b.actions[f].remove(op)
    b.actions.setdefault(22,[]).append(op)
    # Compare alternatives on this one simulator instance.
    original=b.stun_hit
    def alternate(a,u):
        original(a,u)
        if u['stun']>b.f:
            if wait is None:a['recover']=b.f
            else:a['recover']+=wait
    b.stun_hit=alternate
    result=b.run_frames()
    log=result['log']
    s,=[e for e in log if e['event']=='stun']
    end,=[e for e in log if e['event']=='stun_end' and e['name']==s['name']]
    blocks=[e for e in log if e['event']=='block' and e['id']==s['source']]
    hits=[e for e in log if e['event']=='damage' and e['source']==s['source']]
    if [e['target'] for e in hits]!=[blocks[0]['name']]*3+[blocks[1]['name']]:raise ValueError(hits)
    death,=[e for e in log if e['event']=='kill' and e['id']==s['source']]
    last=max(e['end'] for e in log if e['event']=='attack' and e['source']==s['name'] and e['frame']<s['frame'])
    return dict(hits=[e['frame'] for e in hits],duration=end['frame']-s['frame'],
                last_attack_end=last,first_move=s['recover']+wait if wait is not None else s['frame']+1,
                blocks=[e['frame'] for e in blocks],distance=blocks[0]['pos'][0]-blocks[1]['pos'][0],
                kill=death['frame'],outcome=[result[k] for k in ('kills','leaks','frame')])

def readout(a):
    t=a[:,2]
    hits=[float(z[2]) for w,z in zip(a,a[1:]) if w[5]-z[5]>=12 or w[6]-z[6]>=12]
    if len(hits)!=4:raise ValueError(hits)
    # The brightest step catches the onset/removal of the white spiral.
    spans=[]
    for k in (7,8,9):
        diff=np.diff(a[:,k])
        f=t[1:]
        i=np.argmax(np.where((f>=4648)&(f<=4653),diff,-np.inf))
        j=np.argmin(np.where((f>=4856)&(f<=4866),diff,np.inf))
        spans.append([float(f[i]),float(f[j]),float(f[j]-f[i])])
    # Estimate continuous transition times from the HP bar's left edge.
    def plateau(lo,hi):return np.nanmedian(a[(t>=lo)&(t<=hi),3])
    x,y=plateau(4600,4670),plateau(4800,4820)
    k=(t>4685)&(t<4790)
    q=a[k,3];s=t[k]
    mask=(q<=x)&(q>=y)
    for _ in range(3):
        m,b=np.polyfit(s[mask],q[mask],1)
        mask=np.abs(q-(s*m+b))<4
    return dict(hits=hits,spiral=spans,px_per_F=float(-m),
                transitions=[float((x-b)/m),float((y-b)/m)],distance_px=float(x-y))

def audit(folder):
    with (folder/'bars.csv').open() as f:
        rows=list(csv.reader(f))[1:]
    observed=[readout(np.array([[float(x) if x else np.nan for x in r] for r in rows if int(r[0])==v])) for v in range(1,5)]
    models={}
    for mode,wait in [('current',0),('no_post',None),('earlier',-1),('later',1)]:
        model=replay(wait)
        errors=[p-o for a in observed for p,o in zip(model['hits'],a['hits'],strict=True)]
        model.update(errors=errors,within1=sum(abs(x)<=1 for x in errors))
        models[mode]=model
        print(mode,model['hits'],model['within1'],model['kill'])
    for skip in (1,3):
        r=replay(skip=skip)
        if r['hits']!=models['current']['hits']:raise ValueError('changed prefix')
    (folder/'results.json').write_text(json.dumps(dict(observed=observed,models=models),indent=1),'utf8')
if __name__=='__main__':audit(Path(sys.argv[1]))

