import cv2
import json
import csv
import numpy as np
from pathlib import Path

ROOT = Path(r"g:\Videos\an39_risei2\riseiCalculator\git\arknights-agent-lab")
EXP = ROOT / "experiments" / "2026-12-11_cc-bokusen-shokaku"
OUT = EXP / "gemini_review_g275_out"
P2_OUT = OUT / "phase2_flying"
P3_OUT = OUT / "phase3_fish"

def find_telemetry(name):
    for p in [
        OUT / "telemetry" / f"{name}_telemetry_v2.csv",
        EXP / "gemini_review_out" / "telemetry" / f"{name}_telemetry_v2.csv",
        EXP / "gemini_review_out" / f"{name}_telemetry.csv",
        EXP / "gemini_review_out" / "v2_telemetry" / f"{name}_telemetry_v2.csv",
    ]:
        if p.exists():
            return p
    # fallback glob
    for base in [OUT, EXP / "gemini_review_out"]:
        matches = list(base.rglob(f"*{name}*telemetry*.csv"))
        if matches:
            return matches[0]
    return None

def load_telemetry(name_or_path):
    p = Path(name_or_path) if isinstance(name_or_path, Path) else find_telemetry(name_or_path)
    if p is None or not p.exists():
        print(f"WARN: telemetry not found for {name_or_path}")
        return {}
    print(f"Loaded telemetry: {p}")
    rows = {}
    with open(p, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            fr = int(r.get("frame", r.get("frame_idx", 0)))
            val = r.get("est_game_t", r.get("gt", r.get("game_time", r.get("est_game_time"))))
            rows[fr] = float(val) if val not in (None, "", "None") else None
    return rows

def load_homography():
    # Exact D02 1600x900 ground-plane homography used in our Phase 2/3 scripts
    # Load from phase2 script or recompute from known grid points
    # Let's check existing scripts to reuse exact same H
    src = np.array([[0,0],[9,0],[0,5],[9,5]], dtype=np.float32)
    # Wait: let's read exact H from an existing script if present
    return None

# 1. Check D02 stone detonations (22..42s) & exact frames
def make_d02_stones_sheet():
    vid = ROOT / "tmp" / "cc" / "film" / "D02" / "battle.mp4"
    tel = load_telemetry("D02")
    # Build gt -> frame map
    gt_frames = [(gt, fr) for fr, gt in sorted(tel.items()) if gt is not None]
    def frame_at_gt(t_target):
        best = min(gt_frames, key=lambda x: abs(x[0] - t_target))
        return best[1], best[0]

    cap = cv2.VideoCapture(str(vid))
    # Sample every 0.5s from 22.0s to 41.5s (40 frames), crop right side (x=1080..1580, y=280..760)
    tiles = []
    times = [round(22.0 + 0.5 * i, 1) for i in range(40)]
    for t in times:
        fr, gt = frame_at_gt(t)
        cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
        ok, img = cap.read()
        if not ok:
            continue
        crop = img[260:760, 1100:1580].copy()
        crop = cv2.resize(crop, (240, 250))
        cv2.putText(crop, f"f={fr} t={gt:.2f}s", (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0,255,255), 2)
        tiles.append(crop)
    cap.release()
    rows = []
    for r in range(5):
        row = np.hstack(tiles[r*8:(r+1)*8])
        rows.append(row)
    sheet = np.vstack(rows)
    out_p = P2_OUT / "D02_stones_22_42s.png"
    cv2.imwrite(str(out_p), sheet)
    print(f"Saved {out_p} ({sheet.shape})")

    # Also check D02 Wave 3 stones 113.0..139.0s every 1.0s (27 frames -> 3x9)
    cap = cv2.VideoCapture(str(vid))
    tiles2 = []
    times2 = [round(113.0 + 1.0 * i, 1) for i in range(27)]
    for t in times2:
        fr, gt = frame_at_gt(t)
        cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
        ok, img = cap.read()
        if not ok:
            continue
        crop = img[260:760, 1100:1580].copy()
        crop = cv2.resize(crop, (240, 250))
        cv2.putText(crop, f"f={fr} t={gt:.2f}s", (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0,255,255), 2)
        tiles2.append(crop)
    cap.release()
    rows2 = []
    for r in range(3):
        rows2.append(np.hstack(tiles2[r*9:(r+1)*9]))
    sheet2 = np.vstack(rows2)
    out_p2 = P2_OUT / "D02_wave3_stones_113_139s.png"
    cv2.imwrite(str(out_p2), sheet2)
    print(f"Saved {out_p2} ({sheet2.shape})")

# 2. Check G01 F-IND-02 micro-frames: f=7560..7680 (step 4) and f=7800..7880 (step 4)
def make_g01_find02_micro():
    vid = ROOT / "tmp" / "cc" / "film" / "G01" / "battle.mp4"
    tel = load_telemetry("G01")
    cap = cv2.VideoCapture(str(vid))
    # Crop around (3,1)..(5,4): x=480..1080, y=220..700 in 1600x900
    frames1 = list(range(7572, 7692, 4)) # 30 frames = 5x6
    tiles = []
    for fr in frames1:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
        ok, img = cap.read()
        if not ok:
            continue
        gt = tel.get(fr)
        crop = img[230:680, 500:1040].copy()
        crop = cv2.resize(crop, (270, 225))
        lbl = f"f={fr} t={gt:.2f}s" if gt is not None else f"f={fr}"
        cv2.putText(crop, lbl, (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0,255,255), 2)
        tiles.append(crop)
    rows = [np.hstack(tiles[r*6:(r+1)*6]) for r in range(5)]
    out_p = P3_OUT / "G01_FIND02_micro_7572_7688.png"
    cv2.imwrite(str(out_p), np.vstack(rows))
    print(f"Saved {out_p}")

    frames2 = list(range(7780, 7900, 5)) # 24 frames = 4x6
    tiles2 = []
    for fr in frames2:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
        ok, img = cap.read()
        if not ok:
            continue
        gt = tel.get(fr)
        crop = img[230:680, 500:1040].copy()
        crop = cv2.resize(crop, (270, 225))
        lbl = f"f={fr} t={gt:.2f}s" if gt is not None else f"f={fr}"
        cv2.putText(crop, lbl, (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0,255,255), 2)
        tiles2.append(crop)
    cap.release()
    rows2 = [np.hstack(tiles2[r*6:(r+1)*6]) for r in range(4)]
    out_p2 = P3_OUT / "G01_FIND02_micro_7780_7895.png"
    cv2.imwrite(str(out_p2), np.vstack(rows2))
    print(f"Saved {out_p2}")

# 3. Check water8 f=1944..2044 (upper lane (2,0)-(6,2)) every 4 frames
def make_water8_upper_micro():
    vid = ROOT / "tmp" / "cc" / "water8.mp4"
    tel = load_telemetry("water8")
    cap = cv2.VideoCapture(str(vid))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"water8 size: {w}x{h}")
    frames = list(range(1940, 2048, 4)) # 27 frames -> 3x9 or take 24 frames
    # Use step 3 from 1944 to 2046 -> 35 frames, pick 30 key frames
    frames = list(range(1944, 2048, 3))[:30] # 30 frames = 5x6
    if 2044 not in frames:
        frames[-1] = 2044
    tiles = []
    for fr in frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
        ok, img = cap.read()
        if not ok:
            continue
        # Crop upper-middle area: x=25%..78%, y=8%..60%
        x0, x1 = int(w*0.28), int(w*0.76)
        y0, y1 = int(h*0.08), int(h*0.58)
        crop = img[y0:y1, x0:x1].copy()
        crop = cv2.resize(crop, (280, 210))
        gt = tel.get(fr)
        lbl = f"f={fr} t={gt:.2f}s" if gt is not None else f"f={fr}"
        cv2.putText(crop, lbl, (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0,255,255), 2)
        tiles.append(crop)
    cap.release()
    rows = [np.hstack(tiles[r*6:(r+1)*6]) for r in range(5)]
    out_p = P3_OUT / "water8_upper_micro_1944_2044.png"
    cv2.imwrite(str(out_p), np.vstack(rows))
    print(f"Saved {out_p}")

if __name__ == "__main__":
    make_d02_stones_sheet()
    make_g01_find02_micro()
    make_water8_upper_micro()
