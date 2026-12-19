"""Re-enter the verified seven/870 squad from the contract screen only."""
import sys,time,cv2
from pathlib import Path
run=sys.argv[1]
assert run.isalnum()
sys.path.insert(0,'.')
sys.argv=['cc','inspect']
import cc
root=cc.ROOT/'tmp/cc/g3'
def check(ref,boxes):
    im=cv2.cvtColor(cc.frame(),cv2.COLOR_RGB2BGR)
    assert im.shape==(900,1600,3)
    out=root/(run+ref+'.png')
    assert not out.exists()
    cv2.imwrite(str(out),im)
    cv2.imwrite(str(out.with_suffix('.jpg')),cv2.resize(im,(800,450)))
    old=cv2.imread(str(root/(ref+'.png')))
    for x,y,r,b in boxes:
        d=cv2.absdiff(im[y:b,x:r],old[y:b,x:r]).mean()
        if d>8:raise RuntimeError((ref,d))
def tap(x,y):
    cc.tap(x,y)
    time.sleep(2)
cc.be=cc.open_backend(cc.cfg)
try:
    check('contract119',[(940,808,1082,884),(1276,808,1580,875),(1110,5,1590,556)])
    tap(1460,845)
    team=[(131,130,675,461),(130,490,675,820),(1290,130,1460,470),(1300,495,1455,795)]
    check('squad119',team)
    tap(1375,283)
    check('support119',[(155,346,310,816)])
    tap(225,508)
    check('wang119',[(1065,315,1195,448),(1060,535,1190,660),(264,605,450,790),(859,700,1033,789)])
    tap(1103,744)
    check('team119',team)
    print('squad verified')
finally:cc.be.close()
