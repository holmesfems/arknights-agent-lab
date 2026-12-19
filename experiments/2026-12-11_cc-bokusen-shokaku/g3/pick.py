"""Guarded taps inside the quick squad picker only."""
import time,sys,cv2
from pathlib import Path
sys.path.insert(0,'.')
prev,name,*moves=sys.argv[1:]
sys.argv=['cc','inspect']
import cc
cc.be=cc.open_backend(cc.cfg)
root=cc.ROOT/'tmp/cc/g3'
try:
    old=cv2.imread(str(root/(prev+'_full.png')))
    ref=cv2.imread(str(root/'simpleempty_full.png'))
    def frame():
        f=cv2.cvtColor(cc.frame(),cv2.COLOR_RGB2BGR)
        assert f.shape==(900,1600,3)
        assert cv2.absdiff(f[825:875,1150:1440],ref[825:875,1150:1440]).mean()<8
        return f
    assert cv2.absdiff(frame(),old).mean()<12
    for i,m in enumerate(moves):
        x,y=map(int,m.split(','))
        assert (230<x<747 and 49<y<392) or (0<x<220 and 230<y<425)
        cc.tap(x*2,y*2)
        time.sleep(.64)
        f=frame()
        target=root/(name if i+1==len(moves) else name+'_'+str(i))
        assert not Path(str(target)+'_full.png').exists()
        cv2.imwrite(str(target)+'_full.png',f)
        cv2.imwrite(str(target)+'.jpg',cv2.resize(f,(800,450)))
finally:
    cc.be.close()
