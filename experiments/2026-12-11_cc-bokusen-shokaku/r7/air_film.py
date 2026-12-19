"""Read HP bar lengths in pixels, only for the fixed camera on the S recordings."""
from utility_film import S,read_rows,FILM,cv,np,csv,read_fill,r6,OUT,ProcessPoolExecutor
def bars(f):
    def width(x,y):
        b,g,r=f[y,x:x+88].astype(int).T
        mask=(r-b>70)&(r>145)&(g>55)&(g<145)
        return int(np.argmax(np.r_[~mask,True]))
    return [width(x,y) for x,y in ((1306,420),(1334,528),(1366,647))]
def measure(k):
    name=f'G3S{k}'
    v=cv.VideoCapture(str(FILM/name/'battle.mp4'))
    with (FILM/name/'battle.frames.csv').open() as h:
        clock=np.array([float(r['elapsed_sec']) for r in csv.DictReader(h)])
    log={r['id'][:4]:r for r in read_rows(name)}
    def at(step,dt):return int(np.searchsorted(clock,log[step]['wall_s']+dt))
    def frame(j):
        v.set(1,j)
        ok,f=v.read()
        assert ok and f.shape[:2]==(900,1600)
        return f
    result=dict(deploy=log['s023']['game_t'])
    tiles=[]
    for key,start,end,lo,hi in [('first',.65,1.5,36,44),('second',4.65,5.5,17,23)]:
        a=at('s024',start)
        v.set(1,a)
        for j in range(a,at('s024',end)):
            ok,f=v.read()
            if lo<=bars(f)[0]<=hi:
                result[key]=dict(frame=j,bars=bars(f),wall=float(clock[j]))
                if key=='second':result[key]['t']=float(read_fill(f[:,:,::-1],1))
                break
        assert key in result
        tiles.append((j+5,frame(j+5)))
    result['gap']=result['second']['wall']-result['first']['wall']
    for key,j in [('post_ines',at('s024',.6)),('before',at('s024',7.05)),('after',at('s027',.85)),('third',at('s027',1.56))]:
        f=frame(j)
        result[key]=dict(frame=j,bars=bars(f))
        if key!='post_ines':tiles.append((j,f))
    for key in ('after','third'):
        # A zero-length bar can also mean occlusion. Do not infer death.
        result[key]['bars']=[n or None for n in result[key]['bars']]
    v.release()
    crops=[]
    for i,f in tiles:
        img=f[170:445,1150:1430].copy()
        cv.putText(img,f'S{k} f{i}',(2,22),0,.55,(0,255,255))
        crops.append(img)
    return result,np.hstack(crops)
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool:rows=list(pool.map(measure,S))
    data={k:r[0] for k,r in zip(S,rows)}
    r6.save(OUT/'air_film.json',data,True)
    for k,d in data.items(): print(k,round(d['gap'],3),d['second']['t'],d['before'],d['after'])
    assert cv.imwrite(str(OUT/'air_film.jpg'),np.vstack([r[1] for r in rows]))
