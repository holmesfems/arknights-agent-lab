"""Cross-recording check. Follow HP bar continuity, without assuming a turn location."""
from air_film import *
from goal5_soldier_film import detect,tile
def clip(k):
 name=f'G3S{k}'
 v=cv.VideoCapture(str(FILM/name/'battle.mp4'))
 with (FILM/name/'battle.frames.csv').open() as h:
  times=np.array([float(r['elapsed_sec']) for r in csv.DictReader(h)])
 step=next(x for x in read_rows(name) if x['id'].startswith('s027'))
 j=int(np.searchsorted(times,step['wall_s']))
 v.set(1,j)
 return v,j

import json
from math import dist
def track(k):
 v,j=clip(k)
 rows=[]
 tiles=[]
 for i in range(184):
    ok,f=v.read()
    assert ok
    if i<20:continue
    time=float(read_fill(f[:,:,::-1],1))
    if not 27.6<time<33.9:continue
    a=cv.resize(f,(1920,1080))
    bars=[(x,y,w) for x,y,w,h in detect(a) if 1230<x<1560 and 695<y<843 and w>=24]
    if not bars:continue
    if not rows:
        bars=[p for p in bars if p[0]>1500 and p[1]<770]
        if not bars:continue
        x,y,w=min(bars,key=lambda p:p[1])
    else:
        gap=i+j-rows[-1][0]
        if gap>7:break
        last=rows[-1][2][:2]
        x,y,w=min(bars,key=lambda p:dist(last,p[:2]))
        if dist(last,(x,y))>5+3*gap:continue
    rows.append([j+i,round(time,4),[x,y,w],tile(x,y)])
    if i in (45,105,135,180):
        cv.circle(a,(x-6,y+3),4,(255,255,0),-1)
        image=cv.resize(a[536:866,1160:1620],(322,231))
        cv.putText(image,f'S{k} {time:.2f}s',(4,22),0,.55,(0,255,255))
        tiles.append(image)
 v.release()
 while len(tiles)<4:tiles.append(np.zeros((231,322,3),np.uint8))
 return rows,np.hstack(tiles)

if __name__=='__main__':
 results={};sheets=[]
 for k in S:
    rows,sheet=track(k)
    results[k]=rows
    sheets.append(sheet)
    print(k,len(rows),rows[0],rows[-1])
 (OUT/'goal5/corner_film.json').write_text(json.dumps(results,separators=(',',':')),'utf8')
 assert cv.imwrite(str(OUT/'goal5/corner_film.jpg'),np.vstack(sheets))
