"""Detect Kal'tsit bursts by green-white halo, only on the fixed battle view.
Frames in JP recordings are storage indices, with play time read from the HUD.
"""
from bar25 import *
FILM=Path('../../tmp/cc/film')
def video(n):return FILM/f'V8JP{n}'/'battle.mp4' if n else SRC
def scan(n,start,end,cycle,step=2):
    c=cv2.VideoCapture(str(video(n)))
    c.set(1,start)
    k=1 if n else .8
    groups=[]
    for i in range(start,end+1):
        if not c.grab():break
        if (i-start)%step:continue
        frame=c.retrieve()[1]
        y0=int(100*k);x0=int(410*k)
        roi=frame[y0:int(555*k):2,x0:int(1324*k):2].astype('int16')
        b,g,r=roi.transpose(2,0,1)
        y,x=np.where((g>174)&(g>r+8)&(g>b+42)&(r>b+5))
        if len(y)<145*k*k:continue
        t,score=clock25(frame,cycle,not n)
        if score<68: continue
        if not groups or i-groups[-1][-1][0]>6:groups.append([])
        groups[-1].append((i,t,len(y),int((x0+2*x.mean())/k),int((y0+2*y.mean())/k)))
    c.release()
    for g in groups:
        row=max(g,key=lambda h:h[2])
        if len(g)>1:print(*g[0][:2],'peak',*row)
    return groups
def view58(pairs,tag,box=(490,108,1240,440),width=394):
    caps={};cols=[]
    for name,ids in pairs:
        c=cv2.VideoCapture(str(video(name)))
        k=1 if name else .8
        x,y,r,b=[int(v*k)for v in box]
        frames=[]
        for i in ids:
            c.set(1,i)
            img=c.read()[1][y:b,x:r]
            shot=cv2.resize(img,(width,round(width*(box[3]-box[1])/(box[2]-box[0]))))
            cv2.putText(shot,(name or 'CN')+' #'+str(i),(4,18),0,.47,(0,0,0),3)
            cv2.putText(shot,(name or 'CN')+' #'+str(i),(4,18),0,.47,(255,255,255),1)
            frames.append(shot)
        c.release()
        cols.append(np.vstack(frames))
    return cv2.imwrite(str(FILM.parent/(tag+'.jpg')),np.hstack(cols))
