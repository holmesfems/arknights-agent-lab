"""Read-only G3P CSV check. Compare display-based onset and engine candidates."""
from pathlib import Path
import csv,json
import numpy as np

base=Path(__file__).resolve().parent
g3=base.parent/'g3'
fit=json.loads((g3/'pause_fit.json').read_text('utf8'))
out={}
for name,ids,end in [('抜山',('04','05','06'),56),('浪裏玄跳',('10','11','12'),45)]:
    vals=[]
    for i in ids:
        key='G3P'+i
        ref=fit[key]
        assert ref['actual_fps']==60 and ref['dropped']==0
        with (g3/(key+'_motion.csv')).open(encoding='utf-8-sig') as f:
            data=list(csv.DictReader(f))
        hit,normal,*_=ref['frames']
        anchor=next(round(int(x['dp_px'])*29/150) for x in data if int(x['frame'])==hit)
        last=anchor
        phase=[]
        for row in data:
            if int(row['frame'])<normal: continue
            tick=round(int(row['dp_px'])*29/150)
            while tick<last-20: tick+=30
            last=tick
            if int(row['bar_left'] or -1)>0:
                phase.append((tick-anchor,int(row['bar_left'])))
        t,x=np.array(phase).T
        x0=np.median(x[t<14])
        keep=(t>=21)&(t<=end)
        slope,intercept=np.linalg.lstsq(np.column_stack((t[keep],np.ones(keep.sum()))),x[keep],rcond=None)[0]
        est=round(float((x0-intercept)/slope),2)
        first=int(t[x<=x0-2][0])
        assert (est,first)==(ref['fit_F'],ref['first_shift_F'])
        vals.append(est)
    out[name]=dict(ids=ids,fit=vals,display_mae={f:round(float(np.mean(np.abs(np.array(vals)-f))),3)
                                                  for f in (15,16,17,18,22,111)})
print(out)
(base/'pause_fit_check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n','utf8')
