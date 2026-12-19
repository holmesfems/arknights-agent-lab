"""8th HUD count and preceding dagger. Observation only."""
from ines_transition import FILMS,EXTRA,window,cv,np,dump,sys,Path,gray
from kill_review import edges
def collect(k):
    return [(t,i,d,m) for t,i,d,m in window(k,"reset_center2" if k!="A03" else "stamp60",
             lambda im:im[90:330,530:790].copy()) if 63<t<70]
def audit(folder):
    films={k:collect(k) for k in FILMS+EXTRA}
    s=films["D02"]
    refs=[np.median([d.min(axis=2) for _,_,d,_ in part],axis=0) for part in (s[:5],s[-5:])]
    templates=[gray(next(m for _,i,_,m in films[k] if i==n))[43:76,158:180] for k,n in (("D02",3499),("D03",3508),("A04",3489))]
    out={}
    strips=[]
    for k,data in films.items():
        labels=[int(np.abs(refs[1]-d.min(axis=2)).mean()<np.abs(refs[0]-d.min(axis=2)).mean()) for t,i,d,m in data]
        edge,=edges(data,labels)
        hits=[]
        for t,i,_,m in data:
            score=max(float(cv.matchTemplate(gray(m)[39:81,151:187],ref,cv.TM_CCOEFF_NORMED).max()) for ref in templates)
            if score>.60 and 64.4<t<65.1:hits.append((t,i,score))
        row=out[k]=dict(kill=edge["t"],frame=edge["frame"],gap=edge["gap"],shots=hits)
        if len(hits)!=1:continue
        t,i,_=hits[0]
        row["elapsed"]=30*(edge["t"]-t)
        images={j:m for _,j,_,m in data}
        strip=np.hstack([images[i+h][54:180,84:190] for h in range(8)])
        cv.putText(strip,k,(3,18),cv.FONT_HERSHEY_SIMPLEX,.5,(0,255,255),1)
        strips.append(strip)
    if strips and not cv.imwrite(str(folder/"eighth.jpg"),np.vstack(strips)):raise ValueError(folder)
    dump(folder/"eighth.json",out)
    print([(k,round(x["kill"],3),round(x.get("elapsed",-1),1)) for k,x in out.items()])
if __name__=="__main__":audit(Path(sys.argv[1]))


