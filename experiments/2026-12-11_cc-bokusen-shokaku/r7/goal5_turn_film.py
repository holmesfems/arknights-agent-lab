"""Fit incoming and outgoing HP-bar tracks separately, without inferring logic from animation."""
from goal5_corner_film import clip,S,cv,np,read_fill,json,OUT
import sys
DEST=OUT/'goal5'
def bar(f):
 b,g,r=f[598,880:1240].astype(int).T
 mask=(r-b>72)&(r>144)&(g>48)&(g<146)
 return [(int(l+880),int(h-l)) for l,h in np.where(np.diff(np.r_[0,mask,0]))[0].reshape(-1,2) if h-l>=12]

def fit(rows,approx):
    t,x=np.array([[t,x] for j,t,x,w in rows]).T
    # Exclude the immediate reversal. A short plateau may be visual interpolation.
    lines=[]
    for side in (-1,1):
        mask=((t-approx)*side>.17)&((t-approx)*side<.85)
        a,b=np.polyfit(t[mask],x[mask],1)
        mask&=abs(x-(a*t+b))<5
        a,b=np.polyfit(t[mask],x[mask],1)
        lines.append((a,b))
    (a,b),(c,d)=lines
    cross=(d-b)/(a-c)
    floor=np.median(np.sort(x)[:3])
    t0,t1=(floor-b)/a,(floor-d)/c
    return dict(cross=round(float(cross),4),min_px=float(floor),vertex=round(float(a*cross+b),2),
                plateau_f=round(float((t1-t0)*30),2),speed=[round(float(s/132),4) for s in (a,c)],
                left_exit=round(float((1026.8-b)/a),4),right_entry=round(float((1026.8-d)/c),4))

def measure(path):
    v=cv.VideoCapture(path)
    assert v.get(5)==60
    data={};images=[]
    for key,start,end,offset,apex in [('R4',4020,4220,-47.6,21),('R5',4770,4920,-51.05135135,30)]:
        v.set(1,start)
        rows=[]
        for j in range(start,end+1):
            ok,f=v.read()
            assert ok
            hits=bar(f)
            if len(hits)==1:rows.append([j,round(j/60+offset,5),*hits[0]])
            if j in (4070,4115,4160,4190,4825,4866,4900,4920):
                im=f[400:622,903:1223].copy()
                cv.line(im,(124,192),(124,210),(0,255,255),1)
                cv.putText(im,f'{j}  {j/60+offset:.2f}s',(3,20),0,.52,(0,255,255))
                images.append(im)
        data[key]=dict(fit=fit(rows,apex),rows=rows)
    v.release()
    assert cv.imwrite(str(DEST/'turn.jpg'),np.vstack([np.hstack(images[:4]),np.hstack(images[4:])]))
    for k in S:
        v,j=clip(k)
        rows=[]
        for i in range(115):
            ok,f=v.read()
            assert ok
            if i<32:continue
            t=read_fill(f[:,:,::-1],1)
            hits=bar(cv.resize(f,(1920,1080)))
            if len(hits)==1:rows.append([i+j,round(float(t),5),*hits[0]])
        v.release()
        data[f'S{k}']=dict(fit=fit(rows,30),rows=rows)
    return data

if __name__=='__main__':
    data=measure(sys.argv[1] if len(sys.argv)>1 else 'F:/home/videos/2026-12-11 19-09-12.mp4')
    for k,d in data.items():print(k,len(d['rows']),d['fit'])
    (DEST/'turn_film.json').write_text(json.dumps(data,separators=(',',':'),allow_nan=False),'utf8')
