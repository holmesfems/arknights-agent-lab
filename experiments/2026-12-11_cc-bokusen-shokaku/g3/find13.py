"""Re-select the same support only on matching screens after a defeat."""
import sys,time,cv2
from pathlib import Path
sys.path.insert(0,'.')
run,mode=sys.argv[1:]
sys.argv=['cc','inspect']
import cc
cc.be=cc.open_backend(cc.cfg)
root=cc.ROOT/'tmp/cc/g3'
def verify(label,ref,boxes):
    f=cv2.cvtColor(cc.frame(),cv2.COLOR_RGB2BGR)
    assert f.shape==(900,1600,3)
    path=root/(run+label)
    assert not Path(str(path)+'_full.png').exists()
    cv2.imwrite(str(path)+'_full.png',f)
    cv2.imwrite(str(path)+'.jpg',cv2.resize(f,(800,450)))
    old=cv2.imread(str(root/(ref+'_full.png')))
    for l,t,r,b in boxes:
        d=cv2.absdiff(f[t:b,l:r],old[t:b,l:r]).mean()
        if d>8: raise RuntimeError((label,ref,d))
def tap(x,y):
    cc.tap(x,y)
    time.sleep(1.6)
try:
    import numpy as np
    prev='s18d'
    old=cv2.imread(str(root/'s02fr_full.png'))
    for i in range(12):
        name='list'+str(i)
        verify(name,prev,[(20,120,115,864),(151,350,1275,746)])
        tap(1470,47)
        time.sleep(2.3)
        prev=run+'new'+str(i)
        verify('new'+str(i),'s02fr',[(20,120,115,864)])
        f=cv2.imread(str(root/(prev+'_full.png')))
        m=cv2.matchTemplate(f[338:750,135:1540],old[395:727,166:300],cv2.TM_CCOEFF_NORMED)
        _,score,_,(x,y)=cv2.minMaxLoc(m)
        print(i,score,x,y)
        if score>0.97:
            tap(202+x,510)
            verify('support','s02closure',[(1065,315,1195,448),(1060,535,1190,660),(410,609,478,668)])
            break
finally: cc.be.close()
