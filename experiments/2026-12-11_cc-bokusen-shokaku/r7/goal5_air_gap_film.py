"""Measure between the first two interruptions. Frames are video indices."""
from air_film import FILM,cv,np,S,bars,OUT
import json,sys
DEST=OUT/'goal5'

def scan(path,start,end,run50=False):
    v=cv.VideoCapture(str(path))
    v.set(1,start)
    widths=[]
    images=[]
    for j in range(start,end):
        ok,f=v.read()
        assert ok
        if run50:
            assert f.shape[:2]==(1080,1920)
            b,g,r=f[504,1566:1670].astype(int).T
            mask=(r-b>70)&(r>140)&(g<150)
            # Track the right edge from inside the bar, avoiding left-edge effects.
            w=15+int(np.argmax(np.r_[~mask[15:],True])) if mask[15] else 0
            if j in (4100,4144,4180,4250,4300,4340):
                tile=f[298:522,1390:1730].copy()
                cv.putText(tile,f'f{j}  {w}px',(5,21),0,.6,(0,255,255))
                images.append(tile)
        else:
            w=bars(f)[0]
        widths.append(w)
    v.release()
    if images:
        assert cv.imwrite(str(DEST/'air_gap.jpg'),np.vstack([np.hstack(images[:3]),np.hstack(images[3:])]))
    return dict(start=start,widths=widths)

if __name__=='__main__':
    frames=json.loads((OUT/'air_film.json').read_text('utf8'))
    data={'Run50':scan(sys.argv[1] if len(sys.argv)>1 else 'F:/home/videos/2026-12-11 19-09-12.mp4',4070,4351,True)}
    for k in S:
        a=frames[str(k)]
        data[f'S{k}']=scan(FILM/f'G3S{k}'/'battle.mp4',a['first']['frame'],a['second']['frame'])
    for name,row in data.items():
        w=row['widths'][:241] if name=='Run50' else row['widths']
        print(name,np.unique(w,return_counts=True),[int(np.median(x)) for x in np.array_split(w,8)])
    (DEST/'air_gap_film.json').write_text(json.dumps(data),'utf8')
