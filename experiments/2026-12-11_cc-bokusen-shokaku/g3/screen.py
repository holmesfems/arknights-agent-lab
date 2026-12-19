import sys,time,cv2,numpy as np
from pathlib import Path
sys.path.insert(0,'.')
args=sys.argv[1:]
sys.argv=['cc','inspect']
import cc
cc.be=cc.open_backend(cc.cfg)
root=cc.ROOT/'tmp/cc/g3'
prev,name,*moves=args
def get():
    f=cv2.cvtColor(cc.frame(),cv2.COLOR_RGB2BGR)
    assert f.shape==(900,1600,3)
    return f
def save(f,n):
    assert not (root/(n+'_full.png')).exists()
    assert cv2.imwrite(str(root/(n+'_full.png')),f)
    cv2.imwrite(str(root/(n+'.jpg')),cv2.resize(f,(800,450)))
try:
    old=cv2.imread(str(root/(prev+'_full.png')))
    f=get()
    assert cv2.absdiff(f,old).mean()<12,'screen changed'
    for i,m in enumerate(moves):
        p=list(map(int,m.split(',')))
        if len(p)==2: cc.tap(*p)
        else: cc.drag(*p)
        time.sleep(1.25 if i==len(moves)-1 else .65)
        f=get()
        if i<len(moves)-1:
            save(f,name+'_'+str(i))
            assert (f[p[1],p[0],2]>95 and f[p[1],p[0],1]<60 if p[0]<800 and p[0]<460 else cv2.absdiff(f[810:,1140:1450],old[810:,1140:1450]).mean()<5) and cv2.absdiff(f[:80,:450],old[:80,:450]).mean()<6 and cv2.absdiff(f[823:860,1440:1570],old[823:860,1440:1570]).mean()<35,'check group'
    save(f,name)
finally: cc.be.close()
