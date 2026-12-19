"""Ultra-close Phase 1 verification:
1. Run 50 f=298..314 (gt=29.6..33.8s) 3x zoom on (8,1)..(10,5) to determine EXACTLY what erased (9,2) '兵'.
2. Check if initial (9,2) '兵' exists in water8, seven23 (shadow138), E05, B01, G01, and run49/run50.
3. Measure exact DP jumps after every print (#1..#8) in Run 50 and verify 餉事 + extra fish from (0,0), (0,5), (6,0)!
4. Check Tragodia's cage presence on (6,0) at Prints #5 (180s), #6 (220s), #7 (260s), #8 (300s) in Run 50!
"""
import csv
import json
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
EV = os.path.join(OUT, "run50_evidence")
os.makedirs(EV, exist_ok=True)

rows = list(csv.DictReader(open(os.path.join(OUT, "telemetry/run50_telemetry_v2.csv"), encoding="utf-8")))
cap = cv2.VideoCapture("tmp/cc/rec/run50.mp4")

def make_sheet(cap, frames, box, out_path, cols=5, zoom=1.5, rows_meta=None, prefix="run50"):
    x1, y1, x2, y2 = box
    tiles = []
    for fi in frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, fr = cap.read()
        if not ok:
            continue
        sub = fr[y1:y2, x1:x2]
        if zoom != 1.0:
            sub = cv2.resize(sub, (int(sub.shape[1] * zoom), int(sub.shape[0] * zoom)), interpolation=cv2.INTER_CUBIC)
        r = rows_meta[fi] if rows_meta and fi < len(rows_meta) else {}
        gt = r.get("est_game_t", "")
        md = r.get("mode", "")
        lbl = f"{prefix} f={fi} gt={gt}s [{md}]"
        cv2.rectangle(sub, (0, 0), (sub.shape[1], 20), (0, 0, 0), -1)
        cv2.putText(sub, lbl, (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(sub)
    if not tiles:
        return
    h, w = tiles[0].shape[:2]
    rcnt = (len(tiles) + cols - 1) // cols
    canvas = np.zeros((rcnt * h, cols * w, 3), dtype=np.uint8)
    for k, im in enumerate(tiles):
        rr, cc = divmod(k, cols)
        canvas[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = im
    cv2.imwrite(out_path, canvas)
    print(f"Saved {out_path} ({len(tiles)} tiles)")

# 1. Super zoom on (9,2) '兵' around f=298..315 (gt=29.6..34.0s)
make_sheet(cap, list(range(298, 316)), (590, 125, 765, 315),
           os.path.join(EV, "run50_bing_9_2_micro_f298_315.png"), cols=6, zoom=2.0, rows_meta=rows)

# 2. Check Prints #5, #6, #7, #8 with DP + (5,0)-(7,1) + (0,5) side by side!
# Also check exact frames around 153s when '財' is placed on (6,0)
make_sheet(cap, list(range(952, 976, 2)), (330, 40, 620, 185),
           os.path.join(EV, "run50_wealth_place_153s.png"), cols=4, zoom=1.6, rows_meta=rows)

# Check (5,0)-(7,1) every 2 frames around Print #7 (259..265s) and Print #8 (299..305s)
p7_f = [fi for fi in range(1558, 1590) if rows[fi]["mode"] in ("1x", "slow")][:16]
make_sheet(cap, p7_f, (330, 40, 620, 195),
           os.path.join(EV, "run50_p7_wealth_cage_zoom.png"), cols=4, zoom=1.6, rows_meta=rows)

p8_f = [fi for fi in range(1791, 1820) if rows[fi]["mode"] in ("1x", "slow")][:16]
make_sheet(cap, p8_f, (330, 40, 620, 195),
           os.path.join(EV, "run50_p8_wealth_cage_zoom.png"), cols=4, zoom=1.6, rows_meta=rows)

# Check Print #5 (179..185s) and Print #6 (219..225s) on (5,0)-(7,1)
p5_f = [fi for fi in range(1084, 1112) if rows[fi]["mode"] in ("1x", "slow")][:16]
make_sheet(cap, p5_f, (330, 40, 620, 195),
           os.path.join(EV, "run50_p5_wealth_cage_zoom.png"), cols=4, zoom=1.6, rows_meta=rows)

p6_f = [fi for fi in range(1366, 1396) if rows[fi]["mode"] in ("1x", "slow")][:16]
make_sheet(cap, p6_f, (330, 40, 620, 195),
           os.path.join(EV, "run50_p6_wealth_cage_zoom.png"), cols=4, zoom=1.6, rows_meta=rows)

cap.release()

# 3. Print DP trajectory around EVERY print (#1..#8) from run50.mp4.log!
log_entries = [json.loads(line) for line in open("tmp/cc/rec/run50.mp4.log", encoding="utf-8") if line.strip()]
summ = json.load(open(os.path.join(OUT, "telemetry/run50_summary_v2.json"), encoding="utf-8"))
print("\n=== RUN 50 DP & ENEMIES AROUND ALL 8 PRINTS ===")
for pe in summ["print_events"]:
    p_vt = pe["vid_t"]
    print(f"\n--- Print #{pe['print_index']} (exp {pe['expected_game_t']}s, vid_t={p_vt}s, f={pe['frame']}) ---")
    for e in log_entries:
        if p_vt - 2.0 <= e["t"] <= p_vt + 12.0:
            fi = min(len(rows) - 1, int(round(e["t"] * 4.0)))
            print(f"  vt={e['t']:6.2f}s gt={str(rows[fi]['est_game_t']):>7s}s | cost={str(e.get('cost')):>4s} | en={e.get('enemies')} | dl={e.get('deploy_left')} | {e.get('scene')}")
