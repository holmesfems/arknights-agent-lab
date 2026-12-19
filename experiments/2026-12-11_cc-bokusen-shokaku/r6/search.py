"""Frame offsets on an explicit list of action indices. No retries or input repair."""
from engine import *
import argparse
from itertools import product

def shifted(p,changes):
    p=deepcopy(p)
    for i,frames in changes.items():
        e=p['events'][i]
        e['t']=round(e['t']+frames/30,7)
    ts=[a['t'] for a in p['events']]
    return p if min(ts)>=0 and sorted(ts)==ts else None

def evaluate(b,end,indices=(),gate=0):
    r=b.run(end,[gate] if gate else [])
    f=next((f for f in r['frames'] if f['t']==gate),None)
    has_gate=bool(f and not any(e['t']<=gate for e in b.errors) and f['life']>0)
    cause=b.leaks[0] if b.leaks else None
    n=len(b.plan['events'])
    error=b.errors[0] if b.errors else None
    passed=all(i<b.done for i in indices)
    safe=not cause and not error and (b.t>=end or r['outcome']=='VICTORY')
    alive=TRAG in b.units if not error else None
    return dict(actions=r['complete'] and not error,selected=passed,executed=b.done,
                gate_live=has_gate and TRAG in f['units'],
                gate_wall=has_gate and (6,0) in f['stage']['walls'],
                gate_cage=has_gate and any(n.startswith('彷徨の檻') for n in f['units']),
                upper=bool(cause and cause['pos'][1]<0),
                live=alive,wall=(6,0) in b.stage.walls,cages=sum(n.startswith('彷徨の檻') for n in b.units),
                no_leak=safe,win=bool(r['valid'] and r['outcome']=='VICTORY' and b.kills==57),
                status=r['outcome'],reason=error['reason'] if error else None,
                kills=b.kills,through=b.t,leak=cause,
                gate=bool(has_gate and passed and TRAG in f["units"]))

def intervals(values):
    out=[]
    for x in sorted(set(values)):
        if not out or x>out[-1][1]+1:out.append([x,x])
        else:out[-1][1]=x
    return dict(all=out,center=next((a for a in out if a[0]<=0<=a[1]),None),
                nearest=min(out,key=lambda a:0 if a[0]<=0<=a[1] else min(map(abs,a)),default=None))

def sweep(p,ids,width,end,gate,grid=False,**opts):
    cut=min(p['events'][i]['t'] for i in ids)-width/30-.00001
    # A requested checkpoint must not precede the restored state.
    base=snapshot(p,min(cut,gate) if gate else cut,end,**opts)
    offsets=range(-width,width+1)
    trials=product(offsets,repeat=len(ids)) if grid else ((x,)*len(ids) for x in offsets)
    rows=[]
    for ds in trials:
        q=shifted(p,dict(zip(ids,ds)))
        if q is None:
            rows.append(dict(delta=ds,status='ORDER'))
            continue
        r=evaluate(base.fork(q),end,ids,gate)
        rows.append(dict(delta=ds,**r))
    stats={}
    for key in ['selected','actions','live','wall','no_leak','win','gate','gate_live','gate_wall','gate_cage','upper']:
        hits=[r['delta'] for r in rows if r.get(key)]
        stats[key]=dict(count=len(hits))
        if not grid:
            stats[key].update(intervals(x[0] for x in hits))
        elif len(ids)==2:
            stats[key]['strips']={x:intervals(y for a,y in hits if a==x)['all'] for x in offsets}
    return dict(ids=ids,window=width,gate_s=gate,horizon=end,stats=stats,rows=rows)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('plan')
    parser.add_argument('label')
    parser.add_argument('indices',type=int,nargs='+')
    parser.add_argument('--width',type=int,default=15)
    parser.add_argument('--until',type=float,default=210)
    parser.add_argument('--gate',type=float,default=120)
    parser.add_argument('--grid',action='store_true')
    parser.add_argument('--options',type=json.loads,default={})
    args=parser.parse_args()
    r=sweep(read(args.plan),args.indices,args.width,args.until,args.gate,args.grid,**args.options)
    save('sweeps/'+args.label+'.json',r)
    print(args.label,[(k,v['count'],v.get('center')) for k,v in r['stats'].items()])

