import cv2
import csv
import json
import sys
import numpy as np
from pathlib import Path

ROOT = Path(r"g:\Videos\an39_risei2\riseiCalculator\git\arknights-agent-lab")
EXP = ROOT / "experiments" / "2026-12-11_cc-bokusen-shokaku"
G275 = EXP / "g275"
OUT = EXP / "gemini_review_g275_out"
sys.path.insert(0, str(EXP))
sys.path.insert(0, str(G275))
from battle_stage import TILES, ground_path

# ==============================================================================
# PART 1: Mathematical Coexistence Check — loop.py (1-Fortune oscillation) vs G01
# ==============================================================================
goal = (4, -1)
print("=== PART 1: EXACT PATH WEIGHTS FOR W8-06 vs G01 ===")
def eval_origin(origin, high, label):
    x, y = origin
    print(f"  [{label}] origin={origin}, high={sorted(high)}")
    for order, q in enumerate(((x-1,y),(x+1,y),(x,y+1),(x,y-1))):
        t = TILES.get(q, {})
        if t.get("passableMask")!="ALL" or t.get("heightType")!="LOWLAND" or t.get("tileKey") in ("tile_fence","tile_fence_bound","tile_hole","tile_forbidden"):
            continue
        r = ground_path(q, goal, frozenset(high))
        w = sum(1000 if v in high else 1 for v in r[1:]) if r else None
        is_char = (t.get("tileKey") == "tile_character")
        print(f"    order={order} q={q} is_char={str(is_char):5s} w={w} route={r}")

# Board W8-06 (Risk 0 / no (5,3) Camp vs Risk 870 with (5,3) Camp & (6,0) Mtn)
eval_origin((3,2), {(3,1)}, "W8-06 Risk0: (3,1)=Fortune only")
eval_origin((4,2), {(3,1)}, "W8-06 Risk0: (3,1)=Fortune only")
eval_origin((3,2), {(3,1), (5,3), (9,2), (6,0)}, "W8-06 Risk870: (3,1)=Fortune + (5,3)Camp + (6,0)Mtn")
eval_origin((4,2), {(3,1), (5,3), (9,2), (6,0)}, "W8-06 Risk870: (3,1)=Fortune + (5,3)Camp + (6,0)Mtn")
eval_origin((4,3), {(5,3), (9,2), (6,0)}, "G01 f=7870: no (3,1) Fortune, (4,2) Empty")
eval_origin((4,3), {(5,3), (9,2), (6,0), (3,2)}, "G01 f=7870 if (3,2) high-cost")

# Check actual G01 f=7460..7675 to see if Fish2 REALLY came from (4,3) or from (5,2)/(4,2)
# And check G01 & C01 112..122s Tidal Writer paralysis!
def load_tel(name):
    p = OUT / "telemetry" / f"{name}_telemetry_v2.csv"
    rows = []
    with open(p, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            v = r.get("est_game_t")
            if v not in (None, "", "None"):
                rows.append((float(v), int(r["frame"]), int(r.get("paused", 0))))
    return rows

def frame_at(rows, t_tgt):
    unp = [x for x in rows if x[2] == 0]
    cand = unp if unp else rows
    best = min(cand, key=lambda x: abs(x[0] - t_tgt))
    return best[1], best[0]

out_dir = OUT / "phase4_sync"
for vid_name in ("G01", "C01"):
    vid_p = ROOT / "tmp" / "cc" / "film" / vid_name / "battle.mp4"
    if not vid_p.exists():
        continue
    tel = load_tel(vid_name)
    cap = cv2.VideoCapture(str(vid_p))
    # Sample 113.0 .. 122.0s every 0.75s -> 12 frames (2x6), zoomed on (5,2)-(7,4) x=720..1240, y=300..680
    ts = [113.5, 114.5, 115.5, 116.5, 117.2, 117.8, 118.4, 119.0, 119.5, 120.2, 121.0, 122.0]
    tiles = []
    for t in ts:
        fr, gt = frame_at(tel, t)
        cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
        ok, img = cap.read()
        crop = img[280:660, 740:1220].copy()
        crop = cv2.resize(crop, (320, 253))
        cv2.putText(crop, f"{vid_name} f={fr} t={gt:.2f}s", (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (0, 255, 255), 2)
        tiles.append(crop)
    cap.release()
    sheet = np.vstack([np.hstack(tiles[:6]), np.hstack(tiles[6:])])
    out_p = out_dir / f"{vid_name}_tidal_paralysis_113_122s.png"
    cv2.imwrite(str(out_p), sheet)
    print(f"Saved {out_p}")
