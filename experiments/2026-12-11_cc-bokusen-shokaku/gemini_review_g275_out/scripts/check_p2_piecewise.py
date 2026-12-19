import json
import numpy as np
from pathlib import Path

OUT = Path(r"g:\Videos\an39_risei2\riseiCalculator\git\arknights-agent-lab\experiments\2026-12-11_cc-bokusen-shokaku\gemini_review_g275_out\phase2_flying")
with open(OUT / "phase2_tracked_trajectories.json", encoding="utf-8") as f:
    data = json.load(f)

Mz = 1.1467
print("Keys:", list(data.keys()))
for vid in ("D02", "H01"):
    if vid not in data:
        continue
    print(f"\n=== {vid} PIECEWISE VELOCITY (altitude-calibrated / Mz={Mz}) ===")
    # Windows based on D02 observed detonations:
    # Det#2 = 26.62s (exp 32.62s), Det#3 = 30.98s (exp 36.98s), Det#4 = 35.00s (exp 41.00s), Det#5 = 39.22s
    windows = [
        ("31.0-32.6 (4-stone overlap Det2+3)", 31.0, 32.6),
        ("32.65-34.95 (2-stone ONLY Det3)", 32.65, 34.95),
        ("35.05-36.95 (4-stone overlap Det3+4)", 35.05, 36.95),
        ("37.00-39.15 (2-stone ONLY Det4)", 37.00, 39.15),
        ("39.25-41.00 (4-stone overlap Det4+5)", 39.25, 41.00),
    ]
    for tr_name, pts in data[vid].items():
        if not isinstance(pts, list) or len(pts) < 10:
            continue
        ts = np.array([p["gt"] for p in pts])
        # check field names
        if "d_tiles" in pts[0]:
            ds = np.array([p["d_tiles"] for p in pts]) / Mz
        elif "dx_tiles" in pts[0]:
            ds = np.array([p["dx_tiles"] for p in pts]) / Mz
        else:
            print("Point keys:", pts[0].keys())
            break
        print(f"  Track {tr_name} (t={ts[0]:.2f}..{ts[-1]:.2f}s, n={len(ts)}):")
        for lbl, t0, t1 in windows:
            m = (ts >= t0) & (ts <= t1)
            if m.sum() >= 5:
                slope, intercept = np.polyfit(ts[m], ds[m], 1)
                pred = slope * ts[m] + intercept
                ss_res = np.sum((ds[m] - pred)**2)
                ss_tot = np.sum((ds[m] - np.mean(ds[m]))**2)
                r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0
                print(f"    {lbl:38s}: v = {slope:.5f} tiles/s (n={m.sum():2d}, R2={r2:.5f})")
