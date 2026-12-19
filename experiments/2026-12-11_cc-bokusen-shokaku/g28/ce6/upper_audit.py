"""Compare both upper defenders across four recordings. No annotations in combat."""
from pathlib import Path
from statistics import median
import csv,json,sys
import numpy as np

windows={1:[(460,535),(540,580),(612,630),(652,680),(850,880),(895,930),(1740,1780),(1790,1820),(1920,1960),(1970,2010),(2210,2250),(2260,2310),(2320,2360),(2760,2790),(2800,2850),(2860,2900),(3440,3475),(3680,3725),(4420,4465),(4470,4510)],
2:[(220,265),(325,350),(370,400),(850,880),(895,930),(1650,1690),(1830,1870),(1880,1920),(2210,2250),(2260,2310),(2320,2360),(2760,2790),(2800,2850),(2860,2900),(3410,3440),(3530,3565),(3590,3630),(4420,4465),(4470,4510)]}
def detect(a,lane,j,lo,hi):
 b=a[(a[:,3]>=lo)&(a[:,3]<hi)]
 w=b[:,5:7].mean(1)
 if j==0:idx=np.argmax(np.diff(w))+1
 else:
  size=4
  diff=np.array([np.median(w[i-size:i])-np.median(w[i:i+size])+.5*(w[i-1]-w[i]) for i in range(size,len(w)-size)])
  idx=int(np.argmax(diff))+size
 return float(b[idx,3]),int(b[idx,2]),float(w[idx-1]-w[idx])

def spark(raw,clip,lo,hi):
 s=raw[(raw[:,0]==clip)&(raw[:,3]>=lo)&(raw[:,3]<hi)]
 for p,x in zip(s,s[1:]):
  if p[4]<350<=x[4] or x[6]-p[6]>8:
   return float(x[3]),int(x[2]),None
 raise ValueError((clip,lo))

def extract(root):
    raw=np.loadtxt(root/'spark.csv',delimiter=',',skiprows=1)
    for v in range(1,5):
        data=np.loadtxt(root/f'raw{v}.csv',delimiter=',',skiprows=1)
        for lane in (1,2):
            a=data[data[:,1]==lane]
            for j,(lo,hi) in enumerate(windows[lane]):
                hidden=(lane,j) in ((1,2),(1,3),(2,1),(2,2))
                t,i,d=spark(raw,v,lo,hi) if hidden else detect(a,lane,j,lo,hi)
                yield [v,lane,j+1,'spark' if hidden else 'hp',i,t,d]
def simulate(opts,skip):
    from volley_audit import run_chart
    from tail_audit import FORWARD
    result=run_chart(dict(FORWARD,**opts),22,skip)
    log=result['log']
    events={}
    for lane in (1,2):
        name=f'soul1@(4, {lane})'
        hits=[e for e in log if e['event']=='damage' and e['target']==name]
        if len(hits)!=len(windows[lane]):raise ValueError(('count mismatch',lane,len(hits)))
        for j,e in enumerate(hits,1):
            block=next(b for b in log if b['event']=='block' and b['id']==e['source'] and b['name']==name)
            events[lane,j]=(block['frame'],block['pos'][0],e['frame'])
    return events,result
def audit(root):
    observed=list(extract(root))
    report={}
    shift=json.loads((root/'shift.json').read_text()) if (root/'shift.json').exists() else {}
    with (root/'hits.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['model','clip','lane','hit','cue','image','observed_F','width_loss','block_F',
                    'block_X','predicted_F','error_F','synced_error_F'])
        for mode,opts in [('prior',{}),('overlap',dict(overlap_contact=True)),
                          ('wind',dict(wind_contact=True)),('both',dict(overlap_contact=True,wind_contact=True))]:
            events,auto=simulate(opts,0)
            results=[auto]
            for skip in (1,3):
                other,result=simulate(opts,skip)
                if other!=events:raise ValueError('prefix mismatch')
                results.append(result)
            errors={'hp':[],'spark':[]}
            for row in observed:
                v,l,j,cue,i,t,_=row
                block,x,p=events[l,j]
                delta=p-t
                sync=delta+shift.get(str(v),0) if t<780 else delta
                errors[cue].append([delta,sync])
                w.writerow([mode,*row,block,x,p,delta,sync])
            summary={k:[len(vals),*[sum(abs(x)<=1 for x in col) for col in zip(*vals)]] for k,vals in errors.items()}
            summary['ling']=[e['frame'] for e in auto['log'] if e['event']=='damage' and e['target']=='ling']
            summary['baslin']=[e['frame'] for e in results[1]['log'] if e['event']=='damage' and e['target']=='baslin']
            summary['outcomes']=[[r[k] for k in ('kills','leaks','frame')] for r in results]
            report[mode]=summary
            print(mode,summary)
    (root/'summary.json').write_text(json.dumps(report,indent=1),'utf8')
def sync(root,paths):
    from late_sync import motion,compare
    shifts={3:[],4:[]}
    roi=(820,170,1580,670)
    with (root/'alignment.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['clip','start_F','shift_images'])
        for t in [170,225,285,350,380,455,500,566,620,665,710]:
            x=motion(paths[1],891+t,48,roi)
            for v,origin in [(3,1128),(4,917)]:
                s,_=compare(x,motion(paths[v-1],origin+t-5,58,roi))
                w.writerow([v,t,s]);shifts[v].append(s)
    (root/'shift.json').write_text(json.dumps({v:median(s) for v,s in shifts.items()}))

if __name__=='__main__':
    root=Path(sys.argv[1])
    if len(sys.argv)>2:sync(root,sys.argv[2:])
    audit(root)

