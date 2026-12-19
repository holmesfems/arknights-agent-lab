"""Fixed 1600x900 normal-view measurements. No game state or simulator predictions as labels."""
import csv, json, math
import cv2 as cv
import numpy as np
from archive import FILM, archive, OUT, save, sys
sys.path.append(str(OUT.parent))
from gauge import read_fill
from foot import world

PASSES=(102,127,152)  # measurement windows, seconds from the stage schedule
CELLS = dict(A=(3,1), B=(3,2), C=(4,2), D=(4,3))
CENTERS = dict(A=(649,278), B=(644,362), C=(748,362), D=(746,454))
def video(part):
    cap=cv.VideoCapture(str(FILM/part/'battle.mp4'))
    if not cap.isOpened(): raise FileNotFoundError(part)
    return cap

def grab(part,f):
    cap=video(part)
    try:
        cap.set(cv.CAP_PROP_POS_FRAMES,f)
        ok,im=cap.read()
        if not ok: raise ValueError((part,f))
        return im
    finally: cap.release()

def edge(im):
    # Dark red dashed diagonals on a clear tile persist as the stage lighting changes.
    b,g,r=cv.split(im.astype(np.float32))
    return cv.GaussianBlur(r-g,(3,3),0)

def templates():
    im=grab('G3A14',6225)
    empty={k:edge(im[y-28:y+28,x-38:x+38]) for k,(x,y) in CENTERS.items()}
    # B, left strokes of the Fish character. Confirm by normalized local luminance.
    fish=cv.cvtColor(grab('G3A15',8830)[337:382,604:639],cv.COLOR_BGR2GRAY)
    poses=[]
    for f in range(5527,5574,3):
        frame=grab('G3A14',f)
        p=body(frame)
        if p:
            x,y=map(round,p[:2])
            poses.append(cv.cvtColor(frame[y-21:y+21,x-33:x+27],cv.COLOR_BGR2GRAY))
    if not poses: raise ValueError('Missing fish templates')
    return empty,fish,poses

def measure(im,refs):
    empty,fish,_=refs
    cells={}
    for key,(x,y) in CENTERS.items():
        crop=im[y-28:y+28,x-38:x+38]
        score=cv.matchTemplate(edge(crop),empty[key],cv.TM_CCOEFF_NORMED).item()
        gray=cv.cvtColor(im[y-38:y+38,x-49:x+19],cv.COLOR_BGR2GRAY)
        match=cv.matchTemplate(gray,fish,cv.TM_CCOEFF_NORMED).max()
        if score>.76 and match<.5 and cv.cvtColor(crop,cv.COLOR_BGR2GRAY).std()<12: cells[key]='Empty'
        elif match>.72 and score<.55: cells[key]='Fish'
    top=im[151:203,908:978]
    white=(top.min(axis=2)>143)&(np.ptp(top,axis=2)<56)
    if white.mean()>.78: cells['wall']='present'
    return cells

def hp(im):
    # Record the length of the visible orange fill. Cyan ally/token overlap invalidates the read.
    strip=im[497:501,785:902]
    b,g,r=np.median(strip,axis=0).T
    if ((b>160)&(g>140)&(r<150)).sum()>5: return None
    orange=(r>161)&(r-g>78)&(g-b>19)&(g<145)
    spans=np.flatnonzero(np.diff(np.r_[0,orange,0])).reshape(-1,2)
    for x,end in spans:
        if 789<=785+x<=808 and end-x>=10 and end<len(b)-2:
            return [int(785+x),int(end-x)]

def body(im):
    # Upper straight, track the olive body, excluding most of the narrow tail.
    roi=cv.cvtColor(im[139:234,990:1265],cv.COLOR_BGR2HSV)
    mask=cv.inRange(roi,(15,32,90),(39,155,249))
    stats=cv.connectedComponentsWithStats(cv.dilate(mask,np.ones((6,6),np.uint8)))[2]
    valid=[(x+w/2+990,y+h/2+139) for x,y,w,h,a in stats[1:] if 60<=w<=125 and 34<=h<=83 and 1800<a<4200]
    if len(valid)==1:
        x,y=valid[0]
        return [float(x),float(y),round(world(x,209)[0],3)]

def locate(im,poses):
    # Match animation poses separately so the neighbouring courier is not a fish.
    roi=cv.cvtColor(im[135:240,982:1305],cv.COLOR_BGR2GRAY)
    best=(-1,None)
    for pose in poses:
        _,score,_,point=cv.minMaxLoc(cv.matchTemplate(roi,pose,cv.TM_CCOEFF_NORMED))
        if score>best[0]: best=score,point
    if best[0]>=.72:
        x,y=best[1]
        return [x+1015,y+156,round(world(x+1015,209)[0],3),round(best[0],3)]

def windows(log):
    for a,b in zip(log['stream'],log['stream'][1:]):
        if a['part']!=b['part'] or b['status']!='sample' or not 101<b['t']<169: continue
        if b['t']-a['t']<.75 or b.get('selected_ms'): continue
        part=FILM/b['part']
        step=read_step(part,b)
        if step.get('op')!='run' or step.get('speed_mult',1)!=1: continue
        yield a,b

def read_step(part,b):
    return json.loads((part/'plan.json').read_text('utf-8-sig'))['steps'][b['original_step']]

def scan(log,refs):
    data=[]
    for a,b in windows(log):
        part=b['part']
        with (FILM/part/'battle.frames.csv').open(encoding='utf-8-sig') as file:
            stamps={int(r['frame']):float(r['elapsed_sec']) for r in csv.DictReader(file)}
        cap=video(part)
        try:
            first=a['frame']+7
            cap.set(cv.CAP_PROP_POS_FRAMES,first)
            for f in range(first,b['frame']-13):
                if not cap.grab(): raise ValueError((part,f))
                guess=b['t']-(stamps[b['frame']]-stamps[f]-.34)
                if not a['t']+.10<guess<b['t']-.10: continue
                if not any(start+3<guess<start+6 for start in PASSES) and not 102<guess<104 and f%5: continue
                ok,im=cap.retrieve()
                if not ok or im.shape[:2]!=(900,1600): raise ValueError((part,f))
                # Pausing dims the HUD to half brightness even before the full label appears.
                if im[79:106,445:1155,2].max()<190: continue
                cycle=math.floor((guess+18)/40)
                t=float(read_fill(im[:,:,::-1],cycle))
                if not math.isfinite(t) or abs(t-guess)>.5: continue
                o=dict(part=part,f=f,t=round(t,3),cells=measure(im,refs))
                if any(start+3<t<start+5.5 for start in PASSES) and (p:=locate(im,refs[2])): o['body']=p
                if 114<t<140 and (bar:=hp(im)): o['orange']=bar
                if 102<t<104 and (im[162:192,1390:,2]>200).mean()>.18:
                    o['popup_candidate']=True
                data.append(o)
        finally: cap.release()
    return data

if __name__=='__main__':
    refs=templates()
    for name in sys.argv[1:] or ['G3A14','G3A15','G3A16','G3A18']:
        plan,log=archive(name)
        data=scan(log,refs)
        (OUT/(name+'.jsonl')).write_text(''.join(json.dumps(o,separators=(',',':'))+'\n' for o in data),'utf8')
        save(name+'.source.json',dict(parts=log['parts'],events=plan['events'],failed=[o['id'] for o in log['stream'] if o['status']=='failed']))
        print(name,len(data))
