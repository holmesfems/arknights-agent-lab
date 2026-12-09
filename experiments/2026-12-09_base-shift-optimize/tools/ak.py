"""tiny helper: ak.py shot OUT [scale] | tap X Y | drag X1 Y1 X2 Y2 [ms] | seq 'tap 1 2; wait 0.5; shot a.png 0.5'"""
import sys, time
sys.path.insert(0, r"G:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/scripts")
LOG = r"G:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/tmp/promo/actions.log"
import cv2, numpy as np
from ak_backend import open_backend
from daily_farm import load_cfg, to_ref_bgr
cfg = load_cfg(r"G:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/knowledge/profiles/mumu-cn.json")
TAB = chr(9)
NL = chr(10)


def run(be, cmd):
    a = cmd.split()
    if not a:
        return
    with open(LOG, "a", encoding="utf-8") as f:
        f.write("%.3f%s%s%s" % (time.time(), TAB, cmd, NL))
    if a[0] == "shot":
        img = to_ref_bgr(be.capture_full())
        s = float(a[2]) if len(a) > 2 else 1.0
        if s != 1.0:
            img = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        cv2.imwrite(a[1], img)
        print("saved", a[1], img.shape)
    elif a[0] == "tap":
        be.click_rel(float(a[1]) / 1600, float(a[2]) / 900, force=True)
    elif a[0] == "drag":
        ms = float(a[5]) if len(a) > 5 else 600
        be.drag_rel(float(a[1]) / 1600, float(a[2]) / 900, float(a[3]) / 1600, float(a[4]) / 900,
                    duration_ms=ms, force=True)
    elif a[0] == "wait":
        time.sleep(float(a[1]))


with open_backend(cfg) as be:
    if sys.argv[1] == "seq":
        for c in sys.argv[2].split(";"):
            run(be, c.strip())
    else:
        run(be, " ".join(sys.argv[1:]))
