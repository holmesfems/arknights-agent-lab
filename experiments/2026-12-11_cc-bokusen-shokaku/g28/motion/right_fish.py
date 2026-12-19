"""Cross-match right fish poses in two lanes. Template-free export."""
import sys
sys.path.insert(0,"g28/motion")
from escort_motion import window,cv,np,Path,json,f,conditional,project,H
from modes import configure


def measure(k):
    first=window(k,"trago_again",lambda im:im[136:220,1000:1350].copy())
    last=window(k,"drone",lambda im:im[342:488,875:1140].copy())
    # Relative displacement only. Earlier leg anchored by the 8F clock hypothesis.
    refs=[]
    for t,i,d,q in first:
        if 105.3<=t<106.95:
            center=round(project((10-.6*(t-102.8),0)))-1000
            refs.append((t,i,q[:,center-45:center+40]))
    result=[]
    for scale in (1.05,1.10,1.15):
        templates=[(t,i,cv.resize(im,None,fx=scale,fy=scale)) for t,i,im in refs]
        pts=[]
        for t,i,_,im in last:
            if not 113.05<=t<113.60:continue
            score,u,j,x,y=max((s,u,j,x,y) for u,j,ref in templates for _,s,_,(x,y) in
                              [cv.minMaxLoc(cv.matchTemplate(im,ref,cv.TM_CCOEFF_NORMED))])
            if score<.4:continue
            px=x+875+45*scale
            py=project_y(3)
            world=cv.perspectiveTransform(np.float32([[[px,py]]])*.6,H)[0,0,0]
            pts.append([t,i,u,j,px,y+342,round(score,4),float(world)])
        result.append(dict(scale=scale,points=pts,fit=fit(pts)))
    return result


def project_y(y):
    return float(cv.perspectiveTransform(np.float32([[[6,y]]]),np.linalg.inv(H))[0,0,1]/.6)


def fit(pts):
    if len(pts)<8 or pts[-1][0]-pts[0][0]<.22:return None
    t,i,u,j,x,y,s,q=np.asarray(pts).T
    if np.ptp(t-u)>.1:return None
    speed,mid=np.polyfit(t-113.3,q,1)
    residual=float(np.std(q-speed*(t-113.3)))
    if residual>.03:return None
    return dict(speed=float(speed),x=float(mid),residual=residual,n=len(pts))


def predict(p,mode):
    b=configure(type("Trial",(f.Base,),{}),mode)(p,False)
    r=b.run(113.4,[113.3],30)
    ids=[x["id"] for x in r["log"] if x["event"]=="spawn" and x["name"]=="浪裏玄跳"
         and tuple(x["pos"])==(10,0) and 100<=x["t"]<105]
    if len(ids)!=1 or r["errors"]:return None
    return r["frames"][0]["enemies"][str(ids[0])]["pos"]


if __name__=="__main__":
    keys=json.loads(Path(__file__).with_name("cage_v2.json").read_text("utf8"))
    paths={k:p for p in f.PANELS.values() for k in f.ev.observations(p)}
    out={}
    for k in keys:
        points=measure(k)
        p=conditional(f.plan_for(paths[k],k),k,"not_before")
        sims={mode:predict(p,mode) for mode in sys.argv[2:]}
        print(k,[None if not q["fit"] else np.round([q["fit"]["x"],q["fit"]["speed"]],3).tolist()
                 for q in points],sims,flush=True)
        out[k]=dict(tracks=points,sim=sims)
    Path(sys.argv[1]).write_text(json.dumps(out,indent=1),"utf8")
