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
    if mode=='ines':
        verify('skill','ines2',[(0,460,453,890),(1135,820,1440,880)])
        tap(1290,850)
    elif mode=='contract':
        verify('contract','again2',[(930,805,1580,885),(1110,5,1590,556)])
        tap(1440,840)
    else: raise ValueError(mode)
    verify('own','a42foxown',[(270,120,670,830),(1285,118,1467,480),(125,490,290,826)])
    tap(1375,290)
    verify('friends','friends',[(155,346,310,816)])
    tap(229,529)
    verify('support','wang',[(1065,315,1195,448),(1060,535,1190,660),(264,605,450,790),(859,700,1033,789)])
    tap(1040,750)
    verify('team','a42team',[(267,120,670,830),(1289,125,1463,480),(125,490,290,826)])
finally: cc.be.close()
