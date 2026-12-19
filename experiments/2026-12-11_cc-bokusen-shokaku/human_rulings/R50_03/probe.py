import sys,time,cv2
from pathlib import Path
root=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(root/'scripts'))
from ak_mumu import MuMuSession
d=root/'tmp/cc/fish20'
d.mkdir(exist_ok=True)
with MuMuSession() as m:
 def frame():
    f=m.capture_rgb()
    assert f.shape==(900,1600,3)
    return cv2.cvtColor(f,cv2.COLOR_RGB2BGR)
 def snap():
    f=frame()
    cv2.imwrite(str(d/f'{time.time():.3f}.png'),f)
    cv2.imwrite(str(d.parent/'ruling_view.png'),cv2.resize(f,(800,450)))
 snap()
 for line in sys.stdin:
    try:
        if line.strip()=='exit':break
        for op in line.split():
            a=[float(i) for i in op.split(',')]
            p=[round(i*2) for i in a]
            if len(p)==1:time.sleep(a[0])
            if len(p)==2:m.tap_px(*p)
            if len(p)==4:m.drag_px(*p)
        time.sleep(.35)
        snap()
        print('done',flush=True)
    except Exception as e:print(e,flush=True)
