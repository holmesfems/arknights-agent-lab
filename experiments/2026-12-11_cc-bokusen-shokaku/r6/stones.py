"""Isolate generation frame vs link phase vs nearest-enemy tie breaker."""
from engine import *

def one(p,delay,nearest=True):
    q=deepcopy(p)
    q.setdefault('model',{})['stone_nearest']=nearest
    b=Model(q,delay=delay)
    r=b.run(210)
    src={}
    for check in b.checks:
        if not check['ok']: continue
        src[check['t']]=dict(q=check['q'],auto=check.get('auto'),generated=check.get('generated',check['t']),hits=[])
    latest={}
    for x in b.log:
        if x['event']=='device' and x['value']=='Stone' and x['t'] in src:
            for q in ('q','auto'):latest[src[x['t']][q]]=x['t']
        if x['event']=='hit' and x.get('stone_pos') in latest:
            src[latest[x['stone_pos']]]['hits'].append([x['t'],x['target'],x.get('manual')])
    return src,r['outcome']

if __name__=='__main__':
    for name in sys.argv[1:]:
        p=read(HERE/f'inputs/{name}.json')
        base,_=one(p,0)
        results={}
        for delay,near in [(7,True),(8,True),(0,False),(8,False)]:
            s,status=one(p,delay,near)
            results[str(delay)+'_'+str(near)]=dict(status=status,n=len(s),
                 auto=[t for t in base.keys()&s.keys() if base[t]['auto']!=s[t]['auto']],
                 hits=[t for t in base.keys()&s.keys() if base[t]['hits']!=s[t]['hits']],
                 unmatched=sorted(base.keys()^s.keys()),stones=s)
        save('stones/'+name+'.json',dict(base=base,tests=results))
        print(name,len(base),[(len(a['auto']),len(a['hits']),len(a['unmatched'])) for a in results.values()],flush=True)

