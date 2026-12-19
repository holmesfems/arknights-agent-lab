"""JP right-middle coin carrier. Zero-based video frames, independent of simulation."""
import csv,json
from align import FILM,OUT,cv
import numpy as np

def reference(i):
    v=cv.VideoCapture(str(FILM/'G3S17'/'battle.mp4'))
    v.set(1,i)
    im=v.read()[1]
    v.release()
    return im
def analyse():
    numbers=reference(8554)[207:235,1344:1405]
    ring=reference(8567)[372:394,1367:1389]
    rows={}
    panels=[]
    for p in sorted(FILM.glob('G3S*')):
        if not (p/'index.jsonl').exists():continue
        stop=next((x['wall_s'] for x in map(json.loads,(p/'index.jsonl').read_text('utf8').splitlines())
                   if x.get('id')=='s394_hoshiguma_stop' and 'wall_s' in x),None)
        if stop is None:continue
        name=p.name
        v=cv.VideoCapture(str(p/'battle.mp4'))
        start=round(stop*v.get(5))
        v.set(1,start)
        frames={}
        for i in range(start,start+155):
            ok,f=v.read()
            if not ok:break
            frames[i]=f[150:405,1220:1450].copy()
        v.release()
        if not frames:continue
        def match(f,tpl):
            _,s,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(f,tpl,cv.TM_CCOEFF_NORMED))
            return s,x,y
        scores={i:match(f[20:100,80:220],numbers)[0] for i,f in frames.items() if i<start+85}
        def orange(f):
            b,g,r=cv.split(f[31:85,120:190])
            return int(((r>150)&(g<110)&(b<75)).sum())
        hit=next((i for i in scores if i+2 in frames and min(orange(frames[i+j]) for j in range(3))>300),None)
        if hit is None or hit+70 not in frames:
            rows[name]=dict(exclude='no 889 or incomplete',peak=round(max(scores.values()),3))
            continue
        with (p/'battle.frames.csv').open(encoding='utf-8-sig') as fh:
            ts={int(r['frame']):float(r['elapsed_sec']) for r in csv.DictReader(fh)}
        values=[match(frames[i][215:253,60:187],ring) for i in range(hit,hit+71)]
        x=np.array([x+1291 for s,x,y in values])
        t=np.array([(ts[i]-ts[hit])*30 for i in range(hit,hit+71)])
        x0=np.median(x[:13])
        def onset(a,b):
            m,c=np.polyfit(t[a:b],x[a:b],1)
            return round(float((x0-c)/m),3),round(float(m),4)
        fit,slope=onset(23,61)
        first=next((i for i in range(69) if max(x[i:i+3])<=x0-2),None)
        meta=json.loads((p/'battle.meta.json').read_text())
        row=dict(hit=hit,orange=orange(frames[hit]),score=round(scores[hit],3),x0=float(x0),fit=fit,slope=slope,
                 one_px=next((i for i in range(69) if max(x[i:i+3])<=x0-1),None),first=first,first_F=None if first is None else round(float(t[first]),2),
                 alt=onset(30,56)[0],min_corr=round(min(s for s,_,_ in values[:61]),3),
                 max_gap=round(float(max(np.diff(t))),3),dropped=meta['dropped'],x=x.tolist())
        if first is None or not (-1.5<slope<-.9) or row['min_corr']<.55 or row['max_gap']>1.8:
            row['exclude']='check tracking or timestamp'
        rows[name]=row
        if 'exclude' not in row:
            pics=[]
            for j in (-1,0,15,first,22,40):
                g=frames[hit+j][30:252].copy()
                cv.putText(g,f'{name} f{hit+j}',(2,17),0,.47,(0,255,255))
                pics.append(cv.resize(g,(150,145)))
            panels.append(np.hstack(pics))
    return rows,panels

if __name__=='__main__':
    rows,panels=analyse()
    for k,r in rows.items():print(k,*[r.get(a) for a in ('hit','one_px','first','fit','min_corr','max_gap','dropped','exclude')])
    (OUT/'wang_interrupt.json').write_text(json.dumps(rows,indent=1)+'\n','utf8')
    if panels:assert cv.imwrite(str(OUT/'wang_interrupt.jpg'),np.vstack(panels))

