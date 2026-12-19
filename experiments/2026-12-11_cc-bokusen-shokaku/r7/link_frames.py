"""Archive frames for manual direction labelling, normal camera."""
from cage_panels import OUT,cv,json,np
keys=['stone',*['stone'+str(i) for i in range(2,7)],'horse_start','horse_again',*['wave2'+s for s in 'abcdef']]
def frames():
    grid=[]
    for n in (14,15,16,18,19,20,21,22,23):
        root=OUT.parents[2]/'tmp/cc/film'/f'G3A{n}'
        index={o['id']:round(o['wall_s']*30)+18 for o in map(json.loads,(root/'index.jsonl').read_text('utf8').splitlines()) if o['id'] in keys}
        v=cv.VideoCapture(str(root/'battle.mp4'))
        tiles=[]
        try:
            for j,key in enumerate(keys):
                if key=='wave2c' and n in (15,16):index[key]+=17
                v.set(1,index[key])
                ok,im=v.read()
                if not ok: raise ValueError((n,key))
                x,y=(1005,337) if j==6 else (1012,450) if j==7 else (1330,601) if j in (0,1,2,3,8,9,10) else (1294,449)
                a=cv.resize(im[y-166:y+126,x-167:x+90],(119,136),interpolation=cv.INTER_AREA)
                cv.putText(a,f'{n}/{j+1} {index[key]}',(2,13),0,.36,(255,255,255),1)
                tiles.append(a)
        finally:v.release()
        grid.append(np.hstack(tiles))
    if not cv.imwrite(str(OUT/'links.jpg'),np.vstack(grid)): raise IOError()
def earlier():
    tiles=[]
    for n in [2,*range(5,14)]:
        root=OUT.parents[2]/'tmp/cc/film'/f'G3A{n:02}'
        key='stone5' if n==2 else 'wave2a'
        frame=round(next(o['wall_s'] for o in map(json.loads,(root/'index.jsonl').read_text('utf8').splitlines()) if o['id']==key)*30)+18
        v=cv.VideoCapture(str(root/'battle.mp4'))
        v.set(1,frame)
        ok,im=v.read()
        v.release()
        if not ok: raise ValueError(n)
        y=245 if n==2 else 420
        tile=cv.resize(im[y:y+290,1130:1440],(215,201))
        cv.putText(tile,f'A{n} f{frame}',(4,18),0,.5,(255,255,255),1)
        tiles.append(tile)
    if not cv.imwrite(str(OUT/'links_early.jpg'),np.vstack((np.hstack(tiles[:5]),np.hstack(tiles[5:])))):raise IOError()
if __name__=='__main__':
    frames()
    earlier()

