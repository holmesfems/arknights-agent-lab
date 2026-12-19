"""Check HP plateau against simulated first bind for the eighth kill."""
from pulse_bars import Path,sys,np,cv,json,window,panel

def crop(im):
    b,g,r=im[295:420,575:745].astype(np.int16).transpose(2,0,1)
    mask=(r>140)&(r<245)&(r-g>52)&(g-b>10)&(g<155)&(g>50)&(b<103)
    a=cv.morphologyEx(mask.astype(np.uint8),cv.MORPH_OPEN,np.ones((3,3),np.uint8))
    return [(x,y,w,h) for x,y,w,h in cv.connectedComponentsWithStats(a)[2][1:,:4].tolist()
            if 3<=h<=9 and 3<=w<=14 and 35<x<95 and 25<y<118]

def onset(rows):
    for j,(t,i,_,regions) in enumerate(rows[:-8]):
        if rows[j+8][1]!=i+8:continue
        for x,y,w,h in regions:
            if not (45<=y<=81 and 45<=x<=65):continue
            if all(any(abs(yy-y)<=1 and abs(xx-x)<=2 for xx,yy,ww,hh in q)
                   for _,_,_,q in rows[j+1:j+9]):
                return dict(t=t,image=i,x=x+575,y=y+295)

def analyze(data):
    for k,r in data.items():
        log=[json.loads(s) for s in (panel.FILM/k/"index.jsonl").read_text("utf-8-sig").splitlines()]
        j=next(i for i,x in enumerate(log) if x["id"]=="pre_closure")
        stop=r["stop"]=onset(window(k,log[j-1]["id"],crop))
        print(k,stop)
        if stop:
            for mode in ("mag-entry","mag-disk"):
                hits=r[mode]["bind"]
                if hits:r[mode]["stop_error"]=round((hits[0]-stop["t"])*30,3)
    for mode in ("mag-entry","mag-disk"):
        v=[abs(r[mode]["stop_error"]) for r in data.values() if "stop_error" in r[mode]]
        if v:print(mode,len(v),np.percentile(v,[50,90]),sum(e<=5 for e in v))
    return data

if __name__=="__main__":
    data=analyze(json.loads(Path(sys.argv[1]).read_text("utf8")))
    Path(sys.argv[2]).write_text(json.dumps(data,indent=1),"utf8")
