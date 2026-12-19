"""MuMu JP 1600x900. CLI pairs in half size coordinates."""
import sys,time
argv=sys.argv[1:]
sys.argv=['cc','capture']
import cc
be=cc.open_backend(cc.cfg)
assert be.get_size()==(1600,900)
for a in argv:
    if a.startswith('check') and a.isalnum():
        f=cc.cv2.cvtColor(be.capture_full(),cc.cv2.COLOR_RGB2BGR)
        cc.cv2.imwrite(str(cc.ROOT/'tmp/cc'/(a+'.jpg')),cc.cv2.resize(f[:,:455],(230,450)))
        continue
    coords=[int(z)*2 for z in a.split(',')]
    if len(coords)==2:be.click_rel(*cc.rel(*coords),hold_ms=55,force=True)
    elif len(coords)==4:be.drag_rel(*cc.rel(*coords[:2]),*cc.rel(*coords[2:]),duration_ms=420,force=True,start_hold_ms=100,end_hold_ms=130)
    else:time.sleep(coords[0]/2000)
    time.sleep(.39)
time.sleep(.32)
f=cc.cv2.cvtColor(be.capture_full(),cc.cv2.COLOR_RGB2BGR)
cc.cv2.imwrite(str(cc.ROOT/'tmp/cc/check920.jpg'),cc.cv2.resize(f,(800,450)))
cc.cv2.imwrite(str(cc.ROOT/'tmp/cc/check920.png'),f)
be.close()
