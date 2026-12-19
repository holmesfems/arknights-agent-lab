"""Calibrated HUD positions are evaluation data only. Rows are ordered by screen position."""
import sys
sys.path.insert(0,'g28/motion')
from stone_speed import H,cv,np,recording,panel,json,Path
from lateprobe import trace
from math import dist
from statistics import median

def observe(k):
    folder=panel.OUT/f'G3A0{k}'
    wait=[]
    samples=[]
    for t,i,_ in recording(panel,folder.name):
        if not (68.7<t<71 or 97.8<t<98.3 or 104<t<113 and i%3==0 or 116.4<t<117.4):continue
        pic=cv.imread(str(folder/f'{i}.jpg'))
        if pic is None:raise ValueError(i)
        b,g,r=cv.split(pic)
        mask=((r>155)&(g>55)&(g<145)&(b<94)&(r.astype(int)-g>70)).astype("uint8")
        stats=cv.connectedComponentsWithStats(mask)[2][1:]
        rows=sorted((int(x),int(y),int(w)) for x,y,w,h,n in stats if 16<w<56 and 2<=h<=8)
        if t<71:
            for x,y,w in rows:
                if 774<=x<=782 and 398<=y<414 and w>25:wait.append([t,i,y])
            continue
        for x,y,w in rows:
            if not (493<x<627 and 156<y<292 and w<36):continue
            pos=cv.perspectiveTransform(np.float32([[[x+26,y-22]]]),H)[0,0]
            samples.append([t,i,x,y,w,*map(float,pos)])
    still=[t for t,i,y in wait if 403<=y<=405]

    # Quantized band, not a direct measurement of an internal action duration.
    return dict(wait=wait,band=[min(still),max(still)],samples=samples)

def audit(k):
    video=observe(k)
    row=dict(video=video)
    for mode in ('direct-capture','direct-tangent','direct-contact'):
        h,r,t,end,obs=trace(k,mode)
        assert not r["errors"]
        at=sorted((x for x in h if abs(x[0]-t)<=.017),key=lambda x:abs(x[0]-t))
        at=[x for x in at if x[0]==at[0][0]]
        observed=[v for v in video['samples'] if abs(v[0]-t)<.16 and 280<=v[3]<=290]
        point=[median(v[j] for v in observed) for j in (5,6)]
        trg='トラゴーディア'
        aim=[x for x in r['log'] if x['event']=='aim' and x['target']==trg and x['t']>=97]
        shots=[x for x in r['log'] if x['event']=='writer' and x['t']>=97]
        target=next(x['pos'] for x in r['log'] if x['event']=='deploy' and x['name']==trg)
        pos=min((x[2] for x in at),key=lambda p:dist(p,target))
        row[mode]=dict(release=t,contact=end,observed=point,simulated=pos,
            position_error=dist(point,pos),distance=dist(pos,target),apparent_distance=dist(point,target),
            aims=aim,shots=shots,writer_targets=sum(x['target']==trg for x in shots))
        print(k,mode,round(dist(point,pos),3),round(dist(pos,target),3),[a['t'] for a in aim])
    return row

if __name__=='__main__':
    data={k:audit(k) for k in (3,4,5)}
    Path(sys.argv[1]).write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')

