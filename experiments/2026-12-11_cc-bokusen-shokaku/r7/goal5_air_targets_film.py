"""Measure HUD segments on the fixed Run50 camera. Video frames, not game frames."""
from align import OUT,cv as c,read_fill
import numpy as np
import json,sys
DEST=OUT/'goal5'
def bars2(f):
 b,g,r=f[455:805,900:1800].astype('int16').transpose(2,0,1)
 mask=(r-b>80)&(r>150)&(g>55)&(g<145)
 return [(x+900,y+455,w,h) for x,y,w,h,a in c.connectedComponentsWithStats(mask.astype('uint8'))[2][1:].tolist() if w>=5 and h>=2 and h<=9 and a>=w*1.6]

def measure(path):
    v=c.VideoCapture(path)
    v.set(1,4700)
    rows=[]
    tiles=[]
    for j in range(4700,4921):
        ok,f=v.read()
        assert ok and f.shape[:2]==(1080,1920)
        regions=bars2(f)
        def pick(left,right,top,bottom,minwidth):
            return max(([x,y,w] for x,y,w,h in regions if left<=x<=right and
                        top<=y<=bottom and w>=minwidth and h>=5),key=lambda a:a[2],default=None)
        rows.append(dict(frame=j,t=round(float(read_fill(c.resize(f,(1600,900))[:,:,::-1],4))-120,3),
                         mid=pick(1598,1602,628,632,8),low=pick(1636,1641,770,774,15),
                         soldier=pick(1400,1550,720,800,25),walker=pick(940,1120,593,598,22)))
        if j in (4785,4804,4815,4826,4850,4859,4866,4880):
            im=c.resize(f[312:822,904:1804],(540,306))
            c.putText(im,f'f{j}  {rows[-1]["t"]:.2f}s',(6,25),0,.65,(0,255,255),2)
            tiles.append(im)
    v.release()
    assert c.imwrite(str(DEST/'air_targets.jpg'),np.vstack([np.hstack(tiles[i:i+2]) for i in range(0,8,2)]))
    (DEST/'air_targets_film.json').write_text(json.dumps(rows,allow_nan=False),'utf8')

if __name__=='__main__':
    measure(sys.argv[1] if len(sys.argv)>1 else 'F:/home/videos/2026-12-11 19-09-12.mp4')

