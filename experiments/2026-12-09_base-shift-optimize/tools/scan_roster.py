"""Scroll the operator picker and save one capture per page + measured scroll offsets."""
import sys, time, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"G:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/scripts")
import cv2, numpy as np
from ak_backend import open_backend
from daily_farm import load_cfg, to_ref_bgr
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LOG = r"G:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/tmp/promo/actions.log"
cfg = load_cfg(r"G:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/knowledge/profiles/mumu-cn.json")
STRIP = (100, 800)  # y range used to measure the shift
def shift_between(a, b):
    # how many px content moved left from a to b
    ga = cv2.cvtColor(a[STRIP[0]:STRIP[1], 470:1590], cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(b[STRIP[0]:STRIP[1], 470:1590], cv2.COLOR_BGR2GRAY)
    tmpl = gb[:, :300]  # left part of new frame
    res = cv2.matchTemplate(ga, tmpl, cv2.TM_CCOEFF_NORMED)
    _, mx, _, loc = cv2.minMaxLoc(res)
    return loc[0], mx
pages = []
with open_backend(cfg) as be:
    prev = to_ref_bgr(be.capture_full()); total = 0
    cv2.imwrite(f"{OUT}/p00.png", prev); pages.append({"file": "p00.png", "offset": 0})
    for k in range(1, 80):
        open(LOG, "a", encoding="utf-8").write("%.3f%sscan drag %d%s" % (time.time(), chr(9), k, chr(10)))
        be.drag_rel(1450/1600, 560/900, 650/1600, 560/900, duration_ms=1400, end_hold_ms=350, force=True)
        time.sleep(0.6)
        cur = to_ref_bgr(be.capture_full())
        dx, score = shift_between(prev, cur)
        if score < 0.6:
            print("low match", k, score); 
        if dx < 5:
            print("end at page", k, "dx", dx); break
        total += dx
        cv2.imwrite(f"{OUT}/p{k:02d}.png", cur); pages.append({"file": f"p{k:02d}.png", "offset": total, "score": round(score, 3)})
        prev = cur
json.dump(pages, open(f"{OUT}/pages.json", "w"), indent=1)
print(len(pages), "pages, total offset", total)
