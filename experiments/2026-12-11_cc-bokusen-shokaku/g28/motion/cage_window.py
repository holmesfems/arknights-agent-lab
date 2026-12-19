"""Independent 1600x900 recording assay for the right cage. Never used in battle."""
import sys
from math import ceil
sys.path.insert(0,"g28/motion")
from counter_wave import window,cv,np,Path,json,f,conditional
from viewer import simulate

def cyan(im):
    b,g,r=im[483:517,899:1013].astype(np.int16).transpose(2,0,1)
    mask=(b>150)&(g>120)&(b-r>65)&(g-r>30)&(b-g>5)
    stats=cv.connectedComponentsWithStats(mask.astype('uint8'))[2]
    return any(w>22 and 3<=h<=10 for x,y,w,h,n in stats[1:])

def transitions(rows):
    # Reject short flicker and right-censor a transition at the recording boundary.
    out=[]
    state=False
    for a,b,c in zip(rows,rows[1:],rows[2:]):
        if a[2]!=state and a[2]==b[2]==c[2] and b[1]==a[1]+1 and c[1]==b[1]+1:
            state=a[2]
            out.append(a)
    return out

def observe(k):
    rows=[(t,i,v) for action in ('drone','wave2a','wave2b')
          for t,i,_,v in window(k,action,cyan) if 113<=t<=119.55]
    return dict(edges=transitions(rows),start=rows[0][:2],end=rows[-1][:2])

def predict(log,start,end):
    name='彷徨の檻@6,3'
    events=[]
    edges=[]
    states={}
    for x in log:
        if x['t']>end:continue
        kind=x['event']
        if kind=='capture' and tuple(x['pos'])==(6,3):now=False
        elif kind=='hit' and x['target']==name:now=x['hp']>0
        elif kind in ('death','refresh','retreat','expire','deploy','cage_heal') and x.get('name')==name:now=False
        else:continue
        if x['t']>=start:
            events.append(x)
        # Log all hits, but a recording cannot expose an intermediate HP
        # state between two hits resolved on the same game frame.
        frame=ceil(30*x["t"]-2e-6)
        if frame not in states or x["t"]>=states[frame][0]:
            states[frame]=(x["t"],now)
    on=False
    for frame in sorted(states):
        t,now=states[frame]
        if t>=start and now!=on:edges.append((t,now))
        on=now
    return dict(edges=edges,events=events)

def assess(obs,pred):
    # Ordinal comparison, with missing transitions counted separately.
    errors=[]
    for (t,i,on),(s,visible) in zip(obs['edges'],pred['edges']):
        if on!=visible:break
        errors.append(round(30*(s-t),3))
    return errors

if __name__=='__main__':
    marks=Path(sys.argv[1])
    data=json.loads(marks.read_text('utf8')) if marks.exists() else {}
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    for k in ('D02','D03','A05','G01','F01','A04','C01'):
        if k not in data:data[k]=observe(k)
        print(k,data[k]['edges'],data[k]['end'],flush=True)
        marks.write_text(json.dumps(data,indent=1),'utf8')
    report={}
    for mode in sys.argv[3:]:
        rows=report[mode]={}
        for k,v in data.items():
            p=conditional(f.plan_for(paths[k],k),k,'not_before')
            r=simulate(p,120,mode)
            row=rows[k]=predict(r['log'],v['start'][0],v['end'][0])
            row.update(errors_F=assess(v,row),input_errors=r['errors'])
        for j in range(4):
            a=[abs(r['errors_F'][j]) for r in rows.values() if len(r['errors_F'])>j]
            print(mode,j,len(a),sum(x<=5 for x in a),np.percentile(a,[50,90]).round(2) if a else '-')
    Path(sys.argv[2]).write_text(json.dumps(report,ensure_ascii=False,indent=1),'utf8')

