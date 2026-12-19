"""Run50 original and matching G3S right gate. Recorded frames are zero based."""
from wang_interrupt import OUT, FILM, cv, np, json
from pathlib import Path
import csv,sys

def measure(path,anchor,template,original):
    v=cv.VideoCapture(str(path))
    k=2 if original else 1
    scale=1.2 if original else 1
    assert v.get(5)==30*k and v.get(3)==1600*scale
    start=anchor-26*k
    v.set(1,start)
    frames={}
    for i in range(start,anchor+61*k):
        ok,f=v.read()
        assert ok
        frames[i]=f[round(80*scale):round(400*scale),round(1200*scale):round(1450*scale)].copy()
    v.release()
    def area(i,x,y,w,h):
        return frames[i][round((y-80)*scale):round((y+h-80)*scale),round((x-1200)*scale):round((x+w-1200)*scale)]
    def first(predicate):
        return next(i for i in range(start,anchor+3*k) if predicate(i))
    upper=first(lambda i:area(i,1328,182,22,24).mean()<22)
    lower=first(lambda i:area(i,1360,349,30,25).mean()<55)
    def flash(i):return int((area(i,1290,145,30,30).min(2)>210).sum())
    light=first(lambda i:i>upper+10*k and flash(i)>25)
    def coin(i):
        patch=cv.resize(area(i,1230,143,90,87),(90,87))
        # Coin on its way down and left, at one common point in both throws.
        return float(cv.matchTemplate(patch[27:61,49:82],template,cv.TM_CCOEFF_NORMED).max())
    def crossing(t):
        scan=range(t-4*k,t+5*k)
        i=max(scan,key=coin)
        return i,round(coin(i),3)
    one,s1=crossing(anchor+2*k)
    two,s2=crossing(anchor+52*k)
    if original:
        times={i:i/60 for i in frames}
    else:
        with (path.parent/'battle.frames.csv').open(encoding='utf-8-sig') as fh:
            times={int(r['frame']):float(r['elapsed_sec']) for r in csv.DictReader(fh)}
    def span(i,j):return round((times[j]-times[i])*30,3)
    row=dict(upper=upper,lower=lower,flash=light,damage=anchor,coin1=one,coin2=two,
             upper_F=span(upper,light),lower_F=span(lower,anchor),
             visible_F=span(upper,one),gap_F=span(one,two),scores=[s1,s2],
             flash_px=flash(light),prev_px=flash(light-1))
    if min(s1,s2)<.65:
        row.update(coin1=None,coin2=None,visible_F=None,gap_F=None)
    print(path.parent.name,row['upper_F'],row['gap_F'])
    if original:
        tiles=[]
        for i in (upper-1,upper,upper+30,upper+36,light-1,light,one,two):
            tile=cv.copyMakeBorder(frames[i][:235],30,0,0,0,cv.BORDER_CONSTANT,value=(30,25,22))
            cv.putText(tile,'f%d  %+.1fF'%(i,span(upper,i)),(4,21),0,.55,(0,255,255))
            tiles.append(tile)
        assert cv.imwrite(str(OUT/'wang_windup.png'),np.vstack((np.hstack(tiles[:4]),np.hstack(tiles[4:]))))
    return row

if __name__=='__main__':
    path=Path(sys.argv[1] if len(sys.argv)>1 else 'F:/home/videos/2026-12-11 19-09-12.mp4')
    cap=cv.VideoCapture(str(path))
    cap.set(1,17157)
    tpl=cv.resize(cap.read()[1][211:239,1541:1569],(23,23))
    cap.release()
    base=json.loads((OUT/'wang_run50_60.json').read_text('utf8'))
    rows={'Run50':measure(path,base['hit'],tpl,True)}
    for n,a in json.loads((OUT/'wang_interrupt.json').read_text('utf8')).items():
        if 'exclude' not in a:
            rows[n]=measure(FILM/n/'battle.mp4',a['hit'],tpl,False)
    from statistics import mean,median
    clips=list(rows.values())[1:]
    for key in ('upper_F','lower_F','visible_F','gap_F'):
        vals=[x[key] for x in clips if x[key] is not None]
        print(key,len(vals),median(vals))
    for f in (15,18,19):
        print(f,mean(abs(x['upper_F']-f) for x in clips))
    (OUT/'wang_windup.json').write_text(json.dumps(rows,indent=1)+'\n','utf8')
