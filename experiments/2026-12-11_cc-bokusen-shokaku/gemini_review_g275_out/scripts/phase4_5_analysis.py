import cv2
import json
import csv
import numpy as np
from pathlib import Path

ROOT = Path(r"g:\Videos\an39_risei2\riseiCalculator\git\arknights-agent-lab")
EXP = ROOT / "experiments" / "2026-12-11_cc-bokusen-shokaku"
G275 = EXP / "g275"
OUT = EXP / "gemini_review_g275_out"
P4_OUT = OUT / "phase4_sync"
P5_OUT = OUT / "phase5_tactics"
P4_OUT.mkdir(parents=True, exist_ok=True)
P5_OUT.mkdir(parents=True, exist_ok=True)

def load_telemetry(name):
    for p in [
        OUT / "telemetry" / f"{name}_telemetry_v2.csv",
        EXP / "gemini_review_out" / "telemetry" / f"{name}_telemetry_v2.csv",
    ]:
        if p.exists():
            rows = []
            with open(p, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    val = r.get("est_game_t", r.get("gt"))
                    if val not in (None, "", "None"):
                        rows.append((float(val), int(r["frame"]), int(r.get("paused", 0))))
            return rows
    return []

def frame_at_gt(rows, t_target, prefer_unpaused=True):
    if prefer_unpaused:
        unp = [x for x in rows if x[2] == 0]
        cand = unp if unp else rows
    else:
        cand = rows
    best = min(cand, key=lambda x: abs(x[0] - t_target))
    return best[1], best[0]

# --- Helper: Render Simulator Board from frame dict (D02-Q / water8-Q / Run50) ---
with open(ROOT / "tmp" / "cc" / "jp-stage.json", encoding="utf-8") as f:
    JP_STAGE = json.load(f)

MAP_H = len(JP_STAGE["mapData"]["map"])
MAP_W = len(JP_STAGE["mapData"]["map"][0])
# Simulator coordinate conversion: x = col - 1, y = (MAP_H - 1) - row - ... wait let's verify exact mapping!
# Check tile at (0,0), (9,2), (5,3) using battle_stage.py mapping:
# Wait: earlier MAP GRID showed x=0..9, y=0..5 -> 10x6! Let's extract exact 10x6 grid from jp-stage.json
TILES_RAW = JP_STAGE["mapData"]["tiles"]
MAP_GRID = JP_STAGE["mapData"]["map"]
# Find offset: in jp-stage.json map is 8x12 or 7x12?
print(f"jp-stage map shape: {MAP_H} rows x {MAP_W} cols")

import sys
sys.path.insert(0, str(EXP))
sys.path.insert(0, str(G275))
from lab_routes import TILES as SIM_TILES

def render_sim_board(frame_dict, title, size=(640, 360)):
    W, H = size
    canvas = np.full((H, W, 3), 24, dtype=np.uint8)
    # Header
    cv2.putText(canvas, title, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 100), 1, cv2.LINE_AA)
    meta = f"t={frame_dict.get('t',0):.2f}s | Kills={frame_dict.get('kills','?')} | Life={frame_dict.get('life','?')} | DP={frame_dict.get('dp','?')}"
    cv2.putText(canvas, meta, (10, 44), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (200, 240, 255), 1, cv2.LINE_AA)

    # Grid area: x=0..9 (10 cols), y=0..5 (6 rows)
    gx0, gy0 = 20, 56
    cw, ch = 58, 46
    glyphs = frame_dict.get("stage", {}).get("glyphs", {}) if isinstance(frame_dict.get("stage"), dict) else {}
    # Also handle list/dict format of glyphs
    glyph_map = {}
    if isinstance(glyphs, dict):
        for k, v in glyphs.items():
            if isinstance(k, str) and "," in k:
                a, b = k.strip("()[] ").split(",")
                glyph_map[(int(a), int(b))] = v
            elif isinstance(k, tuple):
                glyph_map[k] = v

    for y in range(6):
        for x in range(10):
            x0, y0 = gx0 + x * cw, gy0 + y * ch
            t = SIM_TILES.get((x, y), {})
            tk = t.get("tileKey", "")
            ht = t.get("heightType", "")
            if tk == "tile_character":
                col = (55, 45, 70)
            elif tk == "tile_start":
                col = (35, 35, 110)
            elif tk == "tile_end":
                col = (110, 50, 30)
            elif ht == "HIGHLAND":
                col = (75, 75, 80)
            elif tk in ("tile_fence", "tile_fence_bound", "tile_forbidden", "tile_hole"):
                col = (28, 28, 32)
            else:
                col = (48, 52, 56)
            cv2.rectangle(canvas, (x0, y0), (x0 + cw - 2, y0 + ch - 2), col, -1)
            cv2.rectangle(canvas, (x0, y0), (x0 + cw - 2, y0 + ch - 2), (90, 90, 95), 1)
            cv2.putText(canvas, f"{x},{y}", (x0 + 2, y0 + 11), cv2.FONT_HERSHEY_SIMPLEX, 0.30, (130, 130, 140), 1)
            g = glyph_map.get((x, y))
            if g and g != "Empty":
                gcol = (0, 215, 255) if g == "Fortune" else ((120, 180, 255) if g == "Camp" else ((220, 220, 220) if g == "Mountain" else (80, 120, 255)))
                cv2.putText(canvas, str(g)[:4], (x0 + 4, y0 + ch - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.36, gcol, 1)

    # Draw stones
    for s in frame_dict.get("stones", []):
        pos = s.get("pos") if isinstance(s, dict) else s
        if pos:
            px = int(gx0 + (pos[0] + 0.5) * cw)
            py = int(gy0 + (pos[1] + 0.5) * ch)
            cv2.circle(canvas, (px, py), 8, (180, 180, 180), 2)

    # Draw ally units (including cages & clones)
    units_raw = frame_dict.get("units", {})
    units_iter = []
    if isinstance(units_raw, dict):
        for uname, uval in units_raw.items():
            if isinstance(uval, dict):
                d = dict(uval)
                d.setdefault("name", uname)
                units_iter.append(d)
    elif isinstance(units_raw, list):
        units_iter = [u for u in units_raw if isinstance(u, dict)]
    for u in units_iter:
        pos = u.get("pos")
        if not pos:
            continue
        px = int(gx0 + (pos[0] + 0.5) * cw)
        py = int(gy0 + (pos[1] + 0.5) * ch)
        name = str(u.get("name", u.get("id", "")))
        is_cage = "檻" in name or "cage" in name.lower()
        is_clone = "水影" in name or "clone" in name.lower()
        if is_cage:
            cv2.rectangle(canvas, (px - 22, py - 18), (px + 22, py + 18), (220, 100, 255), 2)
            cv2.putText(canvas, f"CAGE({u.get('hp','?')})", (px - 22, py - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (235, 140, 255), 1)
        elif is_clone:
            cv2.circle(canvas, (px, py), 12, (255, 220, 80), 2)
            cv2.putText(canvas, "CLONE", (px - 18, py + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (255, 230, 100), 1)
        else:
            cv2.circle(canvas, (px, py), 11, (80, 220, 120), -1)
            cv2.putText(canvas, name[:3], (px - 14, py + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.34, (0, 0, 0), 1)

    # Draw enemies
    enemies_raw = frame_dict.get("enemies", [])
    enemies_iter = []
    if isinstance(enemies_raw, dict):
        for ek, ev in enemies_raw.items():
            if isinstance(ev, dict):
                d = dict(ev)
                d.setdefault("id", ek)
                enemies_iter.append(d)
    elif isinstance(enemies_raw, list):
        enemies_iter = [e for e in enemies_raw if isinstance(e, dict)]
    for e in enemies_iter:
        pos = e.get("pos")
        if not pos:
            continue
        px = int(gx0 + (pos[0] + 0.5) * cw)
        py = int(gy0 + (pos[1] + 0.5) * ch)
        kind = str(e.get("kind", e.get("name", "")))
        eid = e.get("id", "")
        hidden = e.get("hidden", False) or e.get("swim", False)
        blk = e.get("blocked_by") or e.get("blocked")
        if "玄跳" in kind or "fish" in kind.lower() or "tjgly" in kind:
            col = (0, 140, 255) if hidden else (0, 255, 255)
            tag = f"F#{eid}" + ("*" if hidden else "")
        elif "墨賊" in kind or "thief" in kind.lower() or "tjgtsz" in kind:
            col = (255, 160, 255)
            tag = f"T#{eid}"
        elif "挟潮" in kind or "tjgsfj" in kind:
            col = (80, 120, 255)
            tag = f"W#{eid}"
        elif "操戈" in kind or "tjgxb" in kind:
            col = (60, 60, 240)
            tag = f"G#{eid}"
        elif "抜山" in kind or "tjgdlb" in kind:
            col = (200, 180, 255)
            tag = f"B#{eid}"
        else:
            col = (140, 140, 255)
            tag = f"#{eid}"
        cv2.circle(canvas, (px, py), 7, col, -1 if not hidden else 2)
        if blk:
            cv2.circle(canvas, (px, py), 10, (255, 100, 255), 1)
        cv2.putText(canvas, tag, (px - 12, py - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.33, col, 1)

    return canvas

# ==============================================================================
# PART 1: RUN 50 FIRST DIVERGENCE ANALYSIS (C_plus_collapse.json vs run50.mp4)
# ==============================================================================
print("\n=== PART 1: RUN 50 C_plus_collapse.json ANALYSIS ===")
with open(G275 / "r50" / "C_plus_collapse.json", encoding="utf-8") as f:
    r50_cplus = json.load(f)
with open(G275 / "r50" / "C_contact.json", encoding="utf-8") as f:
    r50_c = json.load(f)

print("C_plus summary:", r50_cplus.get("summary"))
print("C_plus death:", r50_cplus.get("death"))
print("C_plus stamps:", r50_cplus.get("stamps")[:4])
print("\nC_plus stage events (t <= 115s):")
for ev in r50_cplus.get("stage", []):
    t = ev.get("t", 0)
    if t <= 115:
        print(" ", ev)

print("\nC_plus key log events (t <= 115s, write/steal/spawn/leak/camp/cage/kill of #7,#9,#11):")
for ev in r50_cplus.get("log", []):
    t = ev.get("t", 0)
    if t <= 115:
        k = ev.get("kind", ev.get("event", ""))
        if any(w in str(ev) for w in ("leak", "write", "steal", "camp", "Camp", "操戈", "挟潮", "檻", "cage")):
            print(" ", ev)

# Check run50.mp4 right lane t=19..65s and t=88..112s
r50_tel = load_telemetry("run50")
cap = cv2.VideoCapture(str(ROOT / "tmp" / "cc" / "rec" / "run50.mp4"))
# Extract 24 key frames from run50.mp4 spanning 19.5s to 112.0s
r50_times = [
    19.8, 20.5, 21.5, 23.0, 26.0, 30.0,
    34.0, 37.5, 40.0, 43.0, 46.4, 50.0,
    55.0, 60.5, 62.0, 65.0, 75.0, 85.0,
    90.0, 95.0, 100.5, 105.0, 108.5, 110.5
]
tiles = []
for t in r50_times:
    fr, gt = frame_at_gt(r50_tel, t)
    cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
    ok, img = cap.read()
    # run50 is 800x450; keep right half + top HUD (or full frame resized to 320x180 + right crop)
    # Full frame shows HUD kill count + right side clearly at 360x202
    vis = cv2.resize(img, (360, 202))
    cv2.putText(vis, f"f={fr} t={gt:.2f}s (tgt {t:.1f}s)", (5, 195), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 255, 255), 2)
    tiles.append(vis)
rows = [np.hstack(tiles[r*6:(r+1)*6]) for r in range(4)]
cv2.imwrite(str(P4_OUT / "run50_t20_110s_overview.png"), np.vstack(rows))

# Also 2x zoomed right-side strip (x=420..800, y=90..410) for t=20..52s (18 frames: 3x6)
r50_right_times = [19.8, 20.8, 22.0, 24.0, 27.0, 30.0, 33.0, 35.5, 37.5, 39.5, 41.5, 43.5, 46.0, 48.0, 50.0, 60.5, 90.0, 110.5]
rtiles = []
for t in r50_right_times:
    fr, gt = frame_at_gt(r50_tel, t)
    cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
    ok, img = cap.read()
    crop = img[80:400, 440:795].copy()
    crop = cv2.resize(crop, (320, 288))
    cv2.putText(crop, f"run50 f={fr} t={gt:.2f}s", (5, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (0, 255, 255), 2)
    rtiles.append(crop)
cap.release()
cv2.imwrite(str(P4_OUT / "run50_right_lane_zoom_20_110s.png"), np.vstack([np.hstack(rtiles[r*6:(r+1)*6]) for r in range(3)]))
print("Saved run50_t20_110s_overview.png and run50_right_lane_zoom_20_110s.png")

# ==============================================================================
# PART 2: SYNCHRONIZED SIDE-BY-SIDE VIDEO VS Q-SIMULATOR (D02 & water8)
# ==============================================================================
def make_sync_comparison(vid_name, vid_path, trace_path, times_labels, out_png):
    tel = load_telemetry(vid_name)
    with open(trace_path, encoding="utf-8") as f:
        tr = json.load(f)
    frames = tr.get("frames", [])
    cap = cv2.VideoCapture(str(vid_path))
    rows = []
    for t_tgt, desc in times_labels:
        fr, gt = frame_at_gt(tel, t_tgt)
        cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
        ok, img = cap.read()
        real_vis = cv2.resize(img, (640, 360))
        cv2.putText(real_vis, f"REAL {vid_name} f={fr} t={gt:.2f}s | {desc}", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (0, 255, 255), 2)
        # Nearest sim frame
        sfr = min(frames, key=lambda x: abs(x["t"] - t_tgt))
        sim_vis = render_sim_board(sfr, f"SIM Q ({vid_name}) | {desc}", size=(640, 360))
        rows.append(np.hstack([real_vis, sim_vis]))
    cap.release()
    cv2.imwrite(str(out_png), np.vstack(rows))
    print(f"Saved {out_png}")

make_sync_comparison(
    "D02", ROOT / "tmp" / "cc" / "film" / "D02" / "battle.mp4", G275 / "D02-Q-trace.json",
    [
        (117.3, "Right cage (6,3) intact in REAL vs destroyed/rebuilt in SIM"),
        (119.66, "Right cage release: REAL has 5 enemies (BLK 6) vs SIM 4"),
        (133.0, "(3,1) EMPTY in REAL vs Q #19 already surfaced at (3,0)"),
        (157.5, "Q #19 LEAKS at 157.5s vs REAL survives until 169.37s"),
    ],
    P4_OUT / "sync_D02_video_vs_Q.png"
)

make_sync_comparison(
    "water8", ROOT / "tmp" / "cc" / "water8.mp4", G275 / "water8-Q-trace.json",
    [
        (119.6, "3 Tidal Writers paralyzed in REAL vs 1 in SIM"),
        (122.05, "REAL right cage holds fish & clone alive vs Q clone DEAD"),
        (125.5, "Q Tragodia & Closure DIE vs REAL intact"),
        (134.0, "Q extra fish #76 LEAKS at 134.0s vs REAL survives to 156.72s"),
    ],
    P4_OUT / "sync_water8_video_vs_Q.png"
)

# ==============================================================================
# PART 3: SILVER7 (SilverAsh-first) DAMAGE & SURVIVAL CHECK (28..37s)
# ==============================================================================
print("\n=== PART 3: SILVER7 CHECK ===")
s7_vid = ROOT / "tmp" / "cc" / "silver7.mp4"
if s7_vid.exists():
    cap = cv2.VideoCapture(str(s7_vid))
    # HUMAN_RULINGS Silver-01 says f546..630 is 29.26..36.86s, f558 is 30.76s, f591 is ~34s
    s7_frames = [535, 545, 552, 558, 560, 566, 572, 578, 584, 591, 600, 610, 620, 630, 645, 660]
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    stiles = []
    for fr in s7_frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
        ok, img = cap.read()
        if not ok:
            continue
        # Crop upper-left around (2,0)-(4,1): x=20%..60%, y=5%..45%
        crop = img[int(h*0.04):int(h*0.44), int(w*0.22):int(w*0.62)].copy()
        crop = cv2.resize(crop, (320, 210))
        cv2.putText(crop, f"silver7 f={fr}", (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.60, (0, 255, 255), 2)
        stiles.append(crop)
    cap.release()
    cv2.imwrite(str(P4_OUT / "silver7_silverash_28_38s.png"), np.vstack([np.hstack(stiles[r*4:(r+1)*4]) for r in range(4)]))
    print("Saved silver7_silverash_28_38s.png")

# ==============================================================================
# PART 4: PHASE 5 (bridge_wide.json) TILE BUILDABILITY & RANGE VERIFICATION
# ==============================================================================
print("\n=== PART 5: bridge_wide.json TECHNICAL CHECK ===")
with open(G275 / "search" / "bridge_wide.json", encoding="utf-8") as f:
    bw = json.load(f)
print(f"bridge_wide.json total events: {len(bw['events'])}")
for i, ev in enumerate(bw["events"]):
    print(f"  {i+1:2d}. t={ev['t']:7.3f} op={ev['op']:7s} name={ev.get('name', ev.get('value','')):10s} pos={ev.get('pos')} facing={ev.get('facing')}")

print("\nLeft-column & swap tile properties in SIM_TILES:")
for pos in [(0,0),(0,1),(0,2),(0,3),(0,4),(0,5),(1,0),(1,1),(1,2),(2,1),(2,2),(9,2),(9,3),(9,4),(9,5)]:
    t = SIM_TILES.get(pos, {})
    print(f"  {pos}: tileKey={t.get('tileKey')}, height={t.get('heightType')}, buildable={t.get('buildableType')}, passable={t.get('passableMask')}")

# Check Mantra & Wang exact range cells from ast_*.json
for op_file in ("ast_ウァン.json", "ast_マントラ.json"):
    p = ROOT / "tmp" / "cc" / op_file
    if p.exists():
        d = json.load(open(p, encoding="utf-8"))
        print(f"\n{op_file}: range={d.get('range')}")
        for sk in d.get("skills", []):
            if sk.get("range"):
                print(f"  S{sk['slot']} ({sk['name']}) range={sk['range']}")
