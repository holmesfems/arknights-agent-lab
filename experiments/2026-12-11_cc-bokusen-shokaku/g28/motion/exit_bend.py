"""Offline shape check independent of simulation times and kill counters."""
import sys
sys.path.insert(0,"g28/motion")
from pulse_bars import window,Path,json,cv,np,panel
from stone_speed import H

def bar(im):
    b,g,r=im[360:540,580:850].astype(np.int16).transpose(2,0,1)
    mask=(r>148)&(r<245)&(r-g>62)&(g-b>10)&(g<160)&(g>55)&(b<103)
    a=cv.morphologyEx(mask.astype(np.uint8),cv.MORPH_OPEN,np.ones((3,8),np.uint8))
    return [(x+580,y+360,w) for x,y,w,h in cv.connectedComponentsWithStats(a)[2][1:,:4].tolist()
            if 3<=h<=8 and 9<=w<=15 and 19<=x<=211]

def observed(k):
    rows=[json.loads(s) for s in (panel.FILM/k/"index.jsonl").read_text("utf-8-sig").splitlines()]
    j=next(j for j,x in enumerate(rows) if x["id"]=="pre_closure")
    samples=window(k,"to59",bar)+window(k,rows[j-1]["id"],bar)
    return [[t,i,x,y,w] for t,i,_,bars in samples for x,y,w in bars]

def fit(rows,dx=42,dy=41):
    t,i,x,y,w=np.array(rows).T
    X,Y=cv.perspectiveTransform(np.float32([np.stack([x+dx,y-dy],-1)])*.6,H)[0].T
    diag=(y>=445)&(y<=487)&(x>655)&(x<750)
    side=(y>=380)&(y<=427)&(x>=631)&(x<=650)
    if min(diag.sum(),side.sum())<10:raise ValueError("insufficient visible HP bar")
    a,b=np.polyfit(Y[diag],X[diag],1)
    c,d=np.polyfit(Y[side],X[side],1)
    q=(d-b)/(a-c)
    # At the same screen-derived height, compare x on the two broken lines.
    def residual(exit_x):
        early=3+1.4*(Y[side]-2)
        later=3+exit_x/(2+exit_x/1.4)*Y[side]
        return float(np.median(abs(X[side]-np.maximum(early,later))))
    return dict(turn=[a*q+b,q],diagonal=a,outgoing=c,points=[int(diag.sum()),int(side.sum())],
                old=residual(0),bend=residual(.4))

def audit(names):
    result={}
    for k in names:
        rows=observed(k)
        tests=[fit(rows,x,y) for x in (37,42,47) for y in (36,41,46)]
        result[k]=dict(points=rows,fit=fit(rows),sensitivity=tests)
    for key in ("diagonal","outgoing","turn","old","bend"):
        v=[r["fit"][key] for r in result.values()]
        print(key,np.round(np.percentile(v,[0,50,100],axis=0),4))
    return result

if __name__=="__main__":
    keys=json.loads(Path(sys.argv[1]).read_text("utf8"))
    Path(sys.argv[2]).write_text(json.dumps(audit(keys),indent=1),"utf8")

