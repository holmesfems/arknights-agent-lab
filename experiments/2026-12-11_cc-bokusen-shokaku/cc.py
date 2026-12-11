"""Small helper for the CC run (MuMu 1600x900). Coordinates in px.
python cc.py start | shot NAME [x0 y0 x1 y1] [scale] | tap X Y | drag X0 Y0 X1 Y1 [ms] | state
python cc.py deploy CARDX TX TY DIR    (DIR: left/right/up/down; drag card -> tile, then swipe)
python cc.py run MS   (unpause, wait MS, pause)
"""
import json, sys, time
from pathlib import Path
ROOT = Path(r"G:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab")
sys.path.insert(0, str(ROOT / "scripts"))
import cv2
from ak_backend import open_backend
import state_detect

cfg = json.load(open(ROOT / "knowledge/profiles/mumu-cn.json", encoding="utf-8"))
be = open_backend(cfg)
W, H = be.get_size()
def rel(x, y): return x / W, y / H
def tap(x, y, hold=18): be.click_rel(*rel(x, y), hold_ms=hold, force=True)
def drag(x0, y0, x1, y1, ms=320): be.drag_rel(*rel(x0, y0), *rel(x1, y1), duration_ms=ms, force=True, start_hold_ms=150, end_hold_ms=300)
def frame(): return be.capture_full()
def state(f=None):
    f = frame() if f is None else f
    return state_detect.detect_state(f, cfg)
PAUSE = (1512, 58)
cmd = sys.argv[1]
if cmd in ("start", "waitpause"):
    if cmd == "start": tap(1380, 650)
    t0 = time.time()
    while time.time() - t0 < 60:
        s = state();
        if s.get("scene") == "battle_running":
            for _ in range(40):
                tap(*PAUSE); time.sleep(0.35)
                if state().get("scene") == "battle_paused": break
            break
        time.sleep(0.05)
    print(json.dumps(state(), ensure_ascii=False))
elif cmd == "shot":
    name = sys.argv[2]; f = frame()
    box = [int(v) for v in sys.argv[3:7]] if len(sys.argv) >= 7 else None
    sc = float(sys.argv[7]) if len(sys.argv) >= 8 else 0.5
    g = f[box[1]:box[3], box[0]:box[2]] if box else f
    g = cv2.resize(g, None, fx=sc, fy=sc)
    cv2.imwrite(str(ROOT / f"tmp/cc/{name}.jpg"), cv2.cvtColor(g, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85])
    cv2.imwrite(str(ROOT / f"tmp/cc/{name}_full.png"), cv2.cvtColor(f, cv2.COLOR_RGB2BGR))
    s = state(f); s.pop("cards", None); print(json.dumps(s, ensure_ascii=False))
elif cmd == "tap":
    tap(int(sys.argv[2]), int(sys.argv[3]))
elif cmd == "drag":
    drag(*[int(v) for v in sys.argv[2:6]], ms=int(sys.argv[6]) if len(sys.argv) > 6 else 320)
elif cmd == "deploy":
    cx, tx, ty = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); d = sys.argv[5]
    drag(cx, 820, tx, ty, ms=450)
    time.sleep(0.35)
    if d != "none":
        dx, dy = {"left": (-220, 0), "right": (220, 0), "up": (0, -220), "down": (0, 220)}[d]
        drag(tx, ty, tx + dx, ty + dy, ms=250)
    time.sleep(0.3)
    s = state(); s.pop("cards", None); print(json.dumps(s, ensure_ascii=False))
elif cmd == "run":
    tap(*PAUSE); time.sleep(int(sys.argv[2]) / 1000); tap(*PAUSE); time.sleep(0.3)
    s = state(); s.pop("cards", None); print(json.dumps(s, ensure_ascii=False))
elif cmd == "sel":
    tap(*PAUSE); time.sleep(0.03); tap(int(sys.argv[2]), int(sys.argv[3])); time.sleep(0.08); tap(*PAUSE); time.sleep(0.3)
    s = state(); s.pop("cards", None); print(json.dumps(s, ensure_ascii=False))
elif cmd == "until":
    target = int(sys.argv[2]); lim = float(sys.argv[3]) if len(sys.argv) > 3 else 30
    tap(*PAUSE); t0 = time.time(); last = None
    while time.time() - t0 < lim:
        st = state(); c = st.get("cost")
        if st.get("life") == 0 or st.get("scene") not in ("battle_running", "battle_paused", None): break
        if isinstance(c, int) and c >= target: break
        time.sleep(0.1)
    tap(*PAUSE); time.sleep(0.3)
    s = state(); s.pop("cards", None); s["waited"] = round(time.time() - t0, 1); print(json.dumps(s, ensure_ascii=False))
elif cmd == "state":
    print(json.dumps(state(), ensure_ascii=False))
be.close()
