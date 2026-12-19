"""Observe the stamp graphic and independent HP/counter transitions at 1x."""
import sys
sys.path.insert(0,"g28/motion")
from lane_phase import window,cv,np,json,Path,crop

def sample(im):
    b,g,r=im[490:508,779:942].astype(np.int16).transpose(2,0,1)
    mask=((r>140)&(r-g>60)&(g-b>5)&(g<163)&(g>50)&(b<110)).astype('uint8')
    short=[int(x+779) for x,y,w,h,n in cv.connectedComponentsWithStats(mask)[2][1:]
           if 4<=y<=10 and 8<=w<=16 and 4<=h<=8 and n>32]
    bright=int((im[320:388,790:866].min(axis=2)>150).sum())
    return bright,short,crop(im)

def onset(labels):
    return next(j for j in range(1,len(labels)-2) if not labels[j-1] and all(labels[j:j+3]))

def measure(k,action):
    rows=window(k,action,sample)
    draw=onset([z[0]>1300 for t,i,d,z in rows])
    if action=="trago":
        digits=np.stack([d.min(axis=2) for t,i,d,z in rows])
        a,b=[np.median(part,0) for part in (digits[:5],digits[-5:])]
        if abs(a-b).mean()<10:raise ValueError("counter contrast")
        label=(abs(digits-a).mean((1,2))>abs(digits-b).mean((1,2))).tolist()
        if label!=sorted(label):raise ValueError("counter reversal")
    else:
        label=[len(z[1])==1 for t,i,d,z in rows]
    hit=onset(label)
    if action!="trago":
        xs=[z[1][0] for t,i,d,z in rows[hit:hit+3]]
        if not xs[0]>xs[1]>xs[2]:raise ValueError("stationary bar")
    return dict(signal=rows[hit][:2],previous=rows[hit-1][:2],graphic=rows[draw][:2],
                frames=rows[draw][1]-rows[hit][1],face=rows[hit][-1][-1],
                face_before_graphic=rows[draw-1][-1][-1])

if __name__=="__main__":
    d={}
    for k in sys.argv[2:]:
        d[k]={}
        for action in ("trago","to59"):
            try:d[k][action]=measure(k,action)
            except (StopIteration,ValueError) as exc:
                print("skip",k,action,repr(exc))
        print(k,[(a,v["signal"][0],v["graphic"][0],v["frames"]) for a,v in d[k].items()],flush=True)
    Path(sys.argv[1]).write_text(json.dumps(d,indent=1),"utf8")

