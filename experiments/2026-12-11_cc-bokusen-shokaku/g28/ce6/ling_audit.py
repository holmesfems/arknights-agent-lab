"""CE-6 Ling observations. Extract before importing combat code."""
import csv,sys,json
from pathlib import Path
from collections import defaultdict
from statistics import median

def observed(path):
    groups=defaultdict(list)
    with path.open() as f:
        for r in csv.DictReader(f):
            v,n=int(r['clip']),int(r['shot'])
            lane='3' if n in (1,14,31,32,33,34) else '4'
            groups[v,n].append((float(r['frame']),int(r['staff']),int(r['hp'+lane]),
                               int(r['flash'+lane]),int(r['trail']),int(r['image'])))
    for v in range(1,5):
        for n in range(1,35):
            rows=groups[v,n]
            if not rows:raise ValueError((v,n))
            pairs=list(zip(rows,rows[1:]))
            flashes=[x[0] for p,x in pairs if p[1]<250<=x[1]]
            # The staff edge of clip 3 shot 33 precedes the takeover window.
            staff=None if (v,n)==(3,33) else flashes[0] if flashes else None
            trail=max(x[4] for x in rows if rows[0][0]+6<=x[0]<=rows[0][0]+11)
            if n==34:
                yield v,n,staff,trail,None,None,None,None,None
                continue
            # First bar appearance or a loss coincident with an impact flash.
            changes=[(x[0],x[2]-p[2],x[3],x[5],p[2],x[2]) for p,x in pairs
                     if abs(x[2]-p[2])>=4 and x[3]>=900]
            if n in (1,2,8,15,29):hit=next(x for x in changes if x[1]>0)
            elif n in (31,32,33):
                # Manually reviewed bar transitions, in pixels. Other casters
                # and explosions overlap this lane. Keep these separate.
                end={31:86,32:32,33:12}[n]
                hit,=[x for x in changes if x[1]<0 and x[5]==end]
            else:hit=min(changes,key=lambda x:x[1])
            yield v,n,staff,trail,hit[0],hit[3],hit[4],hit[5],hit[2]

def audit(out):
    obs=list(observed(out/'raw.csv'))
    from tail_audit import FORWARD
    from volley_audit import run_chart
    runs={k:run_chart(FORWARD,22,k)['log'] for k in (0,1,3)}
    rows=[]
    for v,n,staff,trail,t,image,before,after,light in obs:
        log=runs[{1:0,2:0,3:1,4:3}[v]]
        def by(kind):
            return [e for e in log if e.get('name',e.get('source'))=='ling' and e['event']==kind]
        launches,hits=by('launch'),by('hit')
        if len(launches)!=33 or len(hits)!=33:raise ValueError('unexpected count')
        if n==34:
            failed,=by('launch_failed')
            if not any(e['event']=='kill' and e['frame']==failed['frame'] and
                       e['id'] in failed['targets'] for e in log):raise ValueError('target still alive')
            rows.append([v,'cancel',None,staff,trail,None,None,None,None,None,None,None,
                         failed['frame'],failed['scheduled']])
            continue
        a,b=launches[n-1],hits[n-1]
        if a['target']!=b['target']:raise ValueError('changed order')
        rows.append([v,n,image,staff,trail,before,after,light,t,a['frame'],b['frame'],b['frame']-t,None,None])
    with (out/'hits.csv').open('w',newline='',encoding='utf-8-sig') as f:
        csv.writer(f).writerows([['clip','shot','image','staff_F','trail_peak','bar_before','bar_after',
                                  'flash_pixels','observed_F','launch_F','damage_F','error_F','loss_F','scheduled_F'],*rows])
    report={}
    for label,subset in [('all',rows),('isolated',[r for r in rows if r[1] not in (31,32,33)]),
                         *[(str(v),[r for r in rows if r[0]==v]) for v in range(1,5)]]:
        errors=[r[11] for r in subset if r[11]!=None]
        ae=sorted(map(abs,errors))
        report[label]=dict(n=len(ae),within1=sum(x<=1 for x in ae),median=median(ae),
                           p90=ae[(9*len(ae)-1)//10],maximum=max(ae),signed_median=median(errors))
    report['outside']=[r for r in rows if r[11] is not None and abs(r[11])>1]
    (out/'summary.json').write_text(json.dumps(report,indent=1))
    print(report)
if __name__=='__main__':audit(Path(sys.argv[1]))

