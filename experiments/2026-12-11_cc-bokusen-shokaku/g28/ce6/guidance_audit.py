"""Replay the same inputs with two different homing snapshots."""
import csv,json,sys
from pathlib import Path
from volley_audit import PROJECTED,assess,read
from horn_audit import reviewed
from late_sync import audit

PRE_MOVE=dict(PROJECTED,pre_move_tracking=True)

def references(folder):
    for clip in (1,2):
        for i,_,light,ammo,hit in reviewed(clip==2):
            yield clip,i,ammo if ammo is not None else light,hit
    data=read(folder/'central/pre_takeover.csv')
    launches={int(x['ordinal']):float(x['alt_F']) for x in data if x['signal']=='muzzle'}
    for x in data:
        if x['signal']=='blast':
            n=int(x['ordinal'])
            yield 3,n,launches[n],float(x['alt_F'])

def run(folder,out,paths):
    out.mkdir(exist_ok=True,parents=True)
    metrics={}
    with (out/'guidance.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['variant','clip','shot','release','impact','pred_release','pred_impact',
                    'release_error','impact_error','flight_error'])
        for mode,opts in [('current',PROJECTED),('pre_move',PRE_MOVE),
                          ('shorter',dict(PROJECTED,s2_offset=.7))]:
            report,rows=assess(opts,folder,22)
            metrics[mode]=report
            predicted={(v,int(str(n).split('/')[-1]),k):p for v,k,n,t,p,_ in rows
                       if k in ('horn_launch','horn_impact','muzzle','blast')}
            errors=[]
            for v,n,a,b in references(folder):
                x=predicted[v,n,'muzzle' if v==3 else 'horn_launch']
                y=predicted[v,n,'blast' if v==3 else 'horn_impact']
                d=y-x-(b-a)
                w.writerow([mode,v,n,a,b,x,y,x-a,y-b,d])
                errors.append((v,n,d))
            report['flight_outliers']=[x for x in errors if abs(x[-1])>1]
            print(mode,len(errors),report['flight_outliers'],report['outcomes'])
    (out/'summary.json').write_text(json.dumps(metrics,indent=1),'utf8')
    if paths:
        if len(paths)!=3:raise ValueError('supply clips 1,3,4')
        audit(out,paths,PRE_MOVE)

if __name__=='__main__':run(*map(Path,sys.argv[1:3]),list(map(Path,sys.argv[3:])))

