"""Phase 1 precision analysis:
1. Inspect official jp-stage.json map layout & Cloud Thief / Fish routes.
2. Check exact tile grid coordinates on run50 (800x450) and D02 (1600x900).
3. Extract Run 50 f=284..322 (27..36s) frame-by-frame to capture exact moment (9,2) '兵' disappears!
4. Extract D02 42..105s on (9,2) to see what happens to (9,2) '兵' after Cloud Thieves die at 42.9s!
5. Extract Run 50 Prints #5, #6, #7, #8 zoomed on (4,0)..(8,2) to trace '財', Tragodia cage, 餉事, and extra fish!
6. Dump complete Run 50 log + kill timeline (0..311.5s) to JSON/CSV.
"""
import csv
import json
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
EV = os.path.join(OUT, "run50_evidence")
os.makedirs(EV, exist_ok=True)

# 1. Inspect official jp-stage.json
stage = json.load(open("tmp/cc/jp-stage.json", encoding="utf-8"))
md = stage["mapData"]
print(f"Map dimensions: {len(md['map'])} rows x {len(md['map'][0])} cols")
# Print tile map with our (x, y) = (col-1, row-1) where row 0 is top of screen!
# Verify orientation of md['map']: row 0 in Arknights mapData is usually TOP or BOTTOM?
tiles = md["tiles"]
for r_idx, row in enumerate(md["map"]):
    line = []
    for c_idx, tid in enumerate(row):
        t = tiles[tid]
        tk = t["tileKey"].replace("tile_", "")[:5]
        bb = ""
        if t.get("blackboard"):
            for kv in t["blackboard"]:
                if kv["key"] == "zi_tile_type":
                    bb = f"({kv['valueStr'][:3]})"
        line.append(f"{tk}{bb:5s}")
    print(f"map_r={r_idx}: " + " ".join(f"{s:10s}" for s in line))

# Print Cloud Thief routes (7, 8, 9, 17, 18, 19)
print("\n=== CLOUD THIEF ROUTES (jp-stage.json) ===")
for rid in [7, 8, 9, 17, 18, 19]:
    rt = stage["routes"][rid]
    print(f"Route {rid}: mode={rt['motionMode']} start=({rt['startPosition']['col']},{rt['startPosition']['row']}) end=({rt['endPosition']['col']},{rt['endPosition']['row']})")
    for cp in rt["checkpoints"]:
        print(f"   {cp['type']:16s} pos=({cp['position']['col']},{cp['position']['row']}) time={cp['time']} offset=({cp['reachOffset']['x']},{cp['reachOffset']['y']})")

# 2. Extract Run 50 f=284..322 (gt=27.3..36s) on right side to catch (9,2) '兵' vanishing!
rows = list(csv.DictReader(open(os.path.join(OUT, "telemetry/run50_telemetry_v2.csv"), encoding="utf-8")))
cap = cv2.VideoCapture("tmp/cc/rec/run50.mp4")

def make_sheet(cap, frames, box, out_path, cols=5, zoom=1.3, rows_meta=None, prefix="run50"):
    x1, y1, x2, y2 = box
    tiles_im = []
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
        md_s = r.get("mode", "")
        lbl = f"{prefix} f={fi} gt={gt}s [{md_s}]"
        cv2.rectangle(sub, (0, 0), (sub.shape[1], 20), (0, 0, 0), -1)
        cv2.putText(sub, lbl, (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1, cv2.LINE_AA)
        tiles_im.append(sub)
    if not tiles_im:
        return
    h, w = tiles_im[0].shape[:2]
    rcnt = (len(tiles_im) + cols - 1) // cols
    canvas = np.zeros((rcnt * h, cols * w, 3), dtype=np.uint8)
    for k, im in enumerate(tiles_im):
        rr, cc = divmod(k, cols)
        canvas[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = im
    cv2.imwrite(out_path, canvas)
    print(f"Saved {out_path} ({len(tiles_im)} tiles)")

# Non-paused frames from f=288 to f=324
f_vanish = [fi for fi in range(286, 326) if rows[fi]["mode"] in ("1x", "slow")][:25]
make_sheet(cap, f_vanish, (480, 95, 785, 360), os.path.join(EV, "run50_bing_thieves_27_36s.png"),
           cols=5, zoom=1.1, rows_meta=rows)

# Also check when the 4 '兵' tiles appear on x=9 in Run 50 (check 135..265s on right side)!
def find_near(rows_meta, ts):
    res = []
    for t in ts:
        bi, bd = None, 999.0
        for i, r in enumerate(rows_meta):
            if r["est_game_t"] != "" and r["mode"] in ("1x", "slow"):
                d = abs(float(r["est_game_t"]) - t)
                if d < bd:
                    bd = d
                    bi = i
        if bi is not None and bi not in res:
            res.append(bi)
    return res

f_right_bing = find_near(rows, [38, 50, 62, 102, 118, 125, 132, 141, 150, 165, 175, 182, 195, 205, 222, 262])
make_sheet(cap, f_right_bing, (450, 60, 790, 385), os.path.join(EV, "run50_right_bing_history.png"),
           cols=4, zoom=1.0, rows_meta=rows)

# Zoom super closely on (5,0)-(7,1) for Prints #5, #6, #7, #8 to see '財', cage, 餉事, extra fish!
f_p5678_top = find_near(rows, [
    179.5, 180.5, 181.5, 182.5, 184.0,
    219.5, 220.5, 221.5, 222.5, 224.0,
    259.5, 260.5, 261.5, 262.5, 264.0,
    299.5, 300.5, 301.5, 302.5, 304.0,
])
make_sheet(cap, f_p5678_top, (300, 40, 660, 210), os.path.join(EV, "run50_top_wealth_p5678_zoom.png"),
           cols=5, zoom=1.25, rows_meta=rows)

cap.release()

# D02 (30fps HD) 42..106s on right column (x=8..10) to see what happens to (9,2) '兵' after Cloud Thieves die at 42.9s!
d02_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/D02_telemetry_v2.csv", encoding="utf-8")))
cap2 = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")
f_d02_late = find_near(d02_rows, [43.5, 50.0, 59.5, 60.5, 62.0, 65.0, 80.0, 99.5, 100.5, 102.0, 105.0, 120.0])
make_sheet(cap2, f_d02_late, (960, 110, 1580, 760), os.path.join(EV, "D02_HD_bing_43_120s.png"),
           cols=4, zoom=0.62, rows_meta=d02_rows, prefix="D02")
cap2.release()

# 3. Complete run50.mp4.log state change dump (safe against None)
log_entries = [json.loads(line) for line in open("tmp/cc/rec/run50.mp4.log", encoding="utf-8") if line.strip()]
events_out = []
prev = None
for e in log_entries:
    if e.get("scene") not in ("battle_running", "battle_paused"):
        continue
    fi = min(len(rows) - 1, int(round(e["t"] * 4.0)))
    gt = rows[fi]["est_game_t"]
    en = e.get("enemies", [None, 57])[0] if e.get("enemies") else None
    dl = e.get("deploy_left")
    co = e.get("cost")
    changed = prev is None or en != prev[0] or dl != prev[1] or (co is not None and prev[2] is not None and abs(co - prev[2]) >= 8)
    if changed:
        events_out.append({
            "vid_t": e["t"], "frame": fi, "gt": float(gt) if gt != "" else None,
            "enemies": en, "deploy_left": dl, "cost": co, "scene": e["scene"]
        })
    prev = (en, dl, co)

with open(os.path.join(OUT, "run50_log_transitions.json"), "w", encoding="utf-8") as f:
    json.dump(events_out, f, ensure_ascii=False, indent=2)
print(f"\nSaved {len(events_out)} run50 log transitions.")
for ev in events_out[30:]:
    print(f"  vt={ev['vid_t']:6.2f}s f={ev['frame']:4d} gt={str(ev['gt']):>7s}s | en={str(ev['enemies']):>2s}/57 | dl={ev['deploy_left']} | cost={str(ev['cost']):>3s} | {ev['scene']}")
