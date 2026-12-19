import cv2
import json
import csv
import numpy as np
from pathlib import Path

ROOT = Path(r"g:\Videos\an39_risei2\riseiCalculator\git\arknights-agent-lab")
EXP = ROOT / "experiments" / "2026-12-11_cc-bokusen-shokaku"
OUT = EXP / "gemini_review_g275_out"

# 1. Check jp-stage.json routes for enemy_10168_tjgly (fish)
with open(ROOT / "tmp" / "cc" / "jp-stage.json", encoding="utf-8") as f:
    st = json.load(f)

print("=== FISH ROUTES IN jp-stage.json ===")
fish_rids = set()
for w in st.get("waves", []):
    for fr in w.get("fragments", []):
        for a in fr.get("actions", []):
            if a.get("key") == "enemy_10168_tjgly":
                fish_rids.add(a.get("routeIndex"))
for rid in sorted(fish_rids):
    r = st["routes"][rid]
    pts = [(r["startPosition"]["col"], r["startPosition"]["row"])]
    for cp in r.get("checkpoints", []):
        if cp["type"] in ("MOVE", "APPEAR_AT_POS"):
            pts.append((cp["position"]["col"], cp["position"]["row"]))
    pts.append((r["endPosition"]["col"], r["endPosition"]["row"]))
    # convert (col, row) to simulator (x=col-1, y=5-row)
    sim_pts = [(c-1, 5-rw) for c, rw in pts]
    print(f"route {rid}: start_sim={sim_pts[0]} -> end_sim={sim_pts[-1]} | path={sim_pts}")

# Also extraRoutes
for idx, r in enumerate(st.get("extraRoutes", [])):
    pts = [(r["startPosition"]["col"], r["startPosition"]["row"])]
    for cp in r.get("checkpoints", []):
        if cp["type"] in ("MOVE", "APPEAR_AT_POS"):
            pts.append((cp["position"]["col"], cp["position"]["row"]))
    pts.append((r["endPosition"]["col"], r["endPosition"]["row"]))
    sim_pts = [(c-1, 5-rw) for c, rw in pts]
    print(f"extraRoute {idx}: start_sim={sim_pts[0]} -> end_sim={sim_pts[-1]} | path={sim_pts}")

# 2. Piecewise velocity check on D02 & H01 raw tracks (if saved in phase2_flying)
p2_dir = OUT / "phase2_flying"
for p in sorted(p2_dir.glob("*.json")):
    print("P2 json:", p.name)
for p in sorted(p2_dir.glob("*.csv")):
    print("P2 csv:", p.name)

# Check D02 piecewise speed in 2-stone vs 4-stone windows using phase2_velocity_summary or track csv
# Let's see what's inside phase2_velocity_summary.json
vs_path = p2_dir / "phase2_velocity_summary.json"
if vs_path.exists():
    with open(vs_path, encoding="utf-8") as f:
        vs = json.load(f)
    print("phase2_velocity_summary keys:", list(vs.keys()))

# 3. G01 before (f=7380..7570) and after (f=7880..8060) F-IND-02
vid_g01 = ROOT / "tmp" / "cc" / "film" / "G01" / "battle.mp4"
tel_g01 = {}
with open(OUT / "telemetry" / "G01_telemetry_v2.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        val = r.get("est_game_t")
        tel_g01[int(r["frame"])] = float(val) if val not in (None, "", "None") else None

cap = cv2.VideoCapture(str(vid_g01))
# Before: 7380..7560 step 15 (12 frames) + After: 7880..8060 step 15 (12 frames) -> 4x6 sheet
frames_before = list(range(7380, 7560, 15)) # 12
frames_after = list(range(7885, 8065, 15))  # 12
tiles = []
for tag, flist in [("PRE", frames_before), ("POST", frames_after)]:
    for fr in flist:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
        ok, img = cap.read()
        if not ok:
            img = np.zeros((900, 1600, 3), dtype=np.uint8)
        # Wider crop to see both top (3,0)-(4,0) and bottom (3,5) and left (2,3)
        crop = img[120:760, 360:1080].copy()
        crop = cv2.resize(crop, (300, 266))
        gt = tel_g01.get(fr)
        lbl = f"{tag} f={fr} t={gt:.2f}s" if gt is not None else f"{tag} f={fr}"
        cv2.putText(crop, lbl, (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0,255,255), 2)
        tiles.append(crop)
cap.release()
rows = [np.hstack(tiles[r*6:(r+1)*6]) for r in range(4)]
out_g01 = OUT / "phase3_fish" / "G01_FIND02_before_after.png"
cv2.imwrite(str(out_g01), np.vstack(rows))
print(f"Saved {out_g01}")

# 4. Also check G01/plan.json to see what operators/glyphs were placed on (3,2) / (3,1)
g01_plan = ROOT / "tmp" / "cc" / "film" / "G01" / "plan.json"
if g01_plan.exists():
    with open(g01_plan, encoding="utf-8") as f:
        gp = json.load(f)
    print("=== G01 plan steps with knife/mountain/fortune/drone/stone ===")
    for s in gp.get("steps", []):
        if s.get("op") in ("device", "deploy") and s.get("id") not in ("stone", "stone2", "stone3", "stone4", "stone5", "stone6"):
            print(s.get("id"), s.get("op"), s.get("tx"), s.get("ty"), s.get("dir"))
