"""Light screen recorder for the CC run: 4 fps, 800x450 mp4 + a log of time/state.
python rec.py OUT.mp4 [FPS]      (stops when tmp/cc/rec.stop exists)
"""
import json, sys, time
from pathlib import Path
ROOT = Path(r"G:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab")
sys.path.insert(0, str(ROOT / "scripts"))
import cv2
from ak_backend import open_backend
import state_detect

FPS = int(sys.argv[2]) if len(sys.argv) > 2 else 4
if not 1 <= FPS <= 30:
    raise ValueError("FPS must be 1 to 30")
cfg = json.load(open(ROOT / "knowledge/profiles/mumu-cn.json", encoding="utf-8"))
be = open_backend(cfg)
out = sys.argv[1]
stop = ROOT / "tmp/cc/rec.stop"
stop.unlink(missing_ok=True)
vw = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (800, 450))
log = open(out + ".log", "w", encoding="utf-8")
t0 = time.time(); n = 0
while not stop.exists():
    tick = t0 + n / FPS
    f = be.capture_full()
    g = cv2.cvtColor(cv2.resize(f, (800, 450)), cv2.COLOR_RGB2BGR)
    el = time.time() - t0
    cv2.putText(g, f"{el:7.2f}s", (690, 440), 0, 0.5, (0, 255, 255), 1)
    vw.write(g)
    if n % FPS == 0:
        try:
            s = state_detect.detect_state(f, cfg); s.pop("cards", None)
        except Exception as e:
            s = {"err": str(e)}
        s["t"] = round(el, 2); log.write(json.dumps(s, ensure_ascii=False) + "\n"); log.flush()
    n += 1
    d = t0 + n / FPS - time.time()
    if d > 0: time.sleep(d)
vw.release(); log.close(); be.close()
