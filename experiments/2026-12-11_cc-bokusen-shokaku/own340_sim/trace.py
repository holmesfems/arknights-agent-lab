"""Live trace of own340 (+ continuation own340b/c/d): per 0.1 s of video -> stage clock, DP, kills.
Stage clock from the red bar (gauge.read_fill); cycle picked from the step log's game_t.
Usage: py -X utf8 own340_sim/trace.py  -> own340_sim/own340_trace.csv"""
import sys, json, csv, bisect, cv2
from pathlib import Path
HERE = Path(__file__).resolve().parent
EXP = HERE.parent; ROOT = EXP.parent.parent
sys.path.insert(0, str(EXP)); sys.path.insert(0, str(ROOT / "scripts"))
import gauge, state_detect
prof = json.load(open(ROOT / "knowledge/profiles/mumu-cn.json", encoding="utf8"))
FILM = ROOT / "tmp/cc/film"
# game-time base of each recording's step log (own340 logs absolute time; the resumed ones restart at 0)
PARTS = [("own340", 0.0), ("own340b", 238.64), ("own340c", 238.56), ("own340d", 248.3)]
out = []
for run, base in PARTS:
    rows = [json.loads(l) for l in open(FILM / run / "index.jsonl", encoding="utf8")]
    pts = sorted((r["wall_s"], base + (r.get("game_t") or 0)) for r in rows if r.get("wall_s") is not None)
    ws = [p[0] for p in pts]
    v = cv2.VideoCapture(str(FILM / run / "battle.mp4")); fps = v.get(5); i = 0
    while True:
        ok, f = v.read()
        if not ok: break
        if i % 3 == 0:
            w = i / fps
            k = max(0, bisect.bisect_right(ws, w) - 1)
            est = pts[k][1] if pts else base
            rgb = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
            cyc = int((est + 18) // 40)
            try:
                bar = float(gauge.read_fill(rgb, cyc))
                if not (abs(bar - est) < 6): bar = None
            except Exception:
                bar = None
            st = state_detect.detect_state(rgb, prof, with_cards=False, fields={"cost", "enemies"})
            en = st.get("enemies")
            out.append(dict(run=run, video_s=round(w, 2), step_t=round(est, 2), bar_t=None if bar is None else round(bar, 2),
                            cost=st.get("cost"), kills=en[0] if isinstance(en, list) else None))
        i += 1
with open(HERE / "own340_trace.csv", "w", newline="", encoding="utf8") as fh:
    wr = csv.DictWriter(fh, fieldnames=list(out[0])); wr.writeheader(); wr.writerows(out)
print(len(out), "rows")
