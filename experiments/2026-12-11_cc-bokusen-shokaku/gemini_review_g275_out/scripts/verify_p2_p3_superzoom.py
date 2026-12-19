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

# 1. Piecewise velocity from phase2_tracked_trajectories.json
with open(P2_OUT / "phase2_tracked_trajectories.json", encoding="utf-8") as f:
    data = json.load(f)

Mz = 1.1467
windows_d02 = [
    ("31.0-32.6 (Det2+3: 4 stones)", 31.0, 32.6),
    ("32.65-34.95 (Det3 ONLY: 2 stones)", 32.65, 34.95),
    ("35.05-36.95 (Det3+4: 4 stones)", 35.05, 36.95),
    ("37.00-39.15 (Det4 ONLY: 2 stones)", 37.00, 39.15),
    ("39.25-41.00 (Det4+5: 4 stones)", 39.25, 41.00),
]

piecewise_out = {}
for vid in ("D02", "H01"):
    print(f"\n=== {vid} PIECEWISE VELOCITY (altitude-calibrated / Mz={Mz}) ===")
    piecewise_out[vid] = {}
    for tr_name, pts in data[vid].items():
        if not isinstance(pts, list) or len(pts) < 10:
            continue
        ts = np.array([p["gt"] for p in pts])
        # wx decreases as enemy moves left -> displacement d = -(wx - wx[0]) / Mz
        wx = np.array([p["wx"] for p in pts])
        ds = -(wx - wx[0]) / Mz
        slope_all, _ = np.polyfit(ts, ds, 1)
        print(f"  Track {tr_name} (t={ts[0]:.2f}..{ts[-1]:.2f}s, n={len(ts)}, overall v={slope_all:.5f} tiles/s):")
        piecewise_out[vid][tr_name] = {"overall_v": round(float(slope_all), 5), "windows": {}}
        for lbl, t0, t1 in windows_d02:
            m = (ts >= t0) & (ts <= t1)
            if m.sum() >= 5:
                slope, intercept = np.polyfit(ts[m], ds[m], 1)
                pred = slope * ts[m] + intercept
                ss_res = np.sum((ds[m] - pred)**2)
                ss_tot = np.sum((ds[m] - np.mean(ds[m]))**2)
                r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0
                rmse = float(np.sqrt(np.mean((ds[m] - pred)**2)))
                print(f"    {lbl:36s}: v = {slope:.5f} tiles/s (n={m.sum():2d}, R2={r2:.5f}, RMSE={rmse:.5f})")
                piecewise_out[vid][tr_name]["windows"][lbl] = {
                    "v": round(float(slope), 5), "n": int(m.sum()), "r2": round(float(r2), 5)
                }

with open(P2_OUT / "phase2_piecewise_windows.json", "w", encoding="utf-8") as f:
    json.dump(piecewise_out, f, indent=2, ensure_ascii=False)

# 2. 4x Super-zoom of G01 (3,1)..(5,3) around f=7290..7480 (how Fish2 arrived), f=7520..7675, f=7850..7885
tel_g01 = {}
with open(OUT / "telemetry" / "G01_telemetry_v2.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        val = r.get("est_game_t")
        tel_g01[int(r["frame"])] = float(val) if val not in (None, "", "None") else None

cap = cv2.VideoCapture(str(ROOT / "tmp" / "cc" / "film" / "G01" / "battle.mp4"))
# Key unpaused frames spanning Fish2's full lifecycle
key_frames = [
    7320, 7350, 7380, 7410, 7455, 7470,
    7485, 7500, 7515, 7530, 7572, 7576,
    7664, 7666, 7668, 7670, 7672, 7688,
    7855, 7865, 7870, 7873, 7876, 7882
]
tiles = []
for fr in key_frames:
    cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
    ok, img = cap.read()
    # Tight crop on (3,1)..(5,3): x=540..980, y=240..620
    crop = img[240:620, 540:980].copy()
    crop = cv2.resize(crop, (330, 285))
    gt = tel_g01.get(fr)
    lbl = f"f={fr} t={gt:.2f}s" if gt is not None else f"f={fr}"
    cv2.putText(crop, lbl, (5, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0,255,255), 2)
    tiles.append(crop)
cap.release()
rows = [np.hstack(tiles[r*6:(r+1)*6]) for r in range(4)]
out_p = P3_OUT / "G01_FIND02_superzoom_lifecycle.png"
cv2.imwrite(str(out_p), np.vstack(rows))
print(f"Saved {out_p}")
