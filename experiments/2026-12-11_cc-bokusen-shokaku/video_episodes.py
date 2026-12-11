import cv2,numpy as np,json
res=json.load(open('tmp/cc/panel.json'))
on=[t for t,v in res if v>150]
eps=[];s=None;p=None
for t in on:
    if s is None or t-p>0.5:
        if s is not None: eps.append((s,p))
        s=t
    p=t
eps.append((s,p))
json.dump(eps,open('tmp/cc/eps.json','w'))
c=cv2.VideoCapture(r'F:/home/downloads/39479869860-1-192.mp4')
def g(t,lab):
    c.set(0,t*1000);ok,f=c.read();f=cv2.resize(f,(780,439))
    for x in range(0,1280,80):
        X=int(x*780/1280);cv2.line(f,(X,0),(X,8),(0,255,255),1);cv2.putText(f,str(x//80),(X+2,16),0,0.35,(0,255,255),1)
    for y in range(0,720,80):
        Y=int(y*439/720);cv2.line(f,(0,Y),(8,Y),(0,255,255),1);cv2.putText(f,str(y//80),(2,Y+12),0,0.35,(0,255,255),1)
    cv2.putText(f,lab,(30,40),0,0.8,(0,255,255),2);return f
import os
os.makedirs('tmp/cc/ep',exist_ok=True)
for k0 in range(0,len(eps),3):
    rows=[]
    for k in range(k0,min(k0+3,len(eps))):
        s,e=eps[k];rows.append(np.hstack([g(e,f'#{k} {s:.1f}-{e:.1f}'),g(e+0.6,'+0.6')]))
    cv2.imwrite(f'tmp/cc/ep/{k0:03d}.jpg',np.vstack(rows),[cv2.IMWRITE_JPEG_QUALITY,88])
print(len(eps))
