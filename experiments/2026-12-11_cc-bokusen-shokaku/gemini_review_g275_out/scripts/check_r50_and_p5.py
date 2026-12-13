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

# 1. Compare C_contact vs C_plus_collapse in Run 50 (t = 20..65s)
with open(G275 / "r50" / "C_contact.json", encoding="utf-8") as f:
    c_ok = json.load(f)
with open(G275 / "r50" / "C_plus_collapse.json", encoding="utf-8") as f:
    c_plus = json.load(f)
with open(EXP / "g25_run50" / "plan.json", encoding="utf-8") as f:
    r50_plan = json.load(f)

print("=== RUN 50 PLAN (t <= 60s) ===")
for ev in r50_plan.get("events", []):
    if ev.get("t", 0) <= 60:
        print(f"  t={ev['t']:6.2f} {ev.get('op'):8s} {ev.get('name', ev.get('value','')):14s} pos={ev.get('pos')} dir={ev.get('facing')}")

print("\n=== RUN 50 C_contact (NO initial (9,2) Camp) vs C_plus (WITH initial (9,2) Camp) t=20..55s ===")
print("-- C_contact kills & stage (t=20..55s) --")
for ev in c_ok.get("log", []):
    if 20 <= ev.get("t", 0) <= 55 and ev.get("event") in ("kill", "deploy", "spawn"):
        if ev.get("event") == "kill" or ev.get("name") in ("挟潮・来", "操戈") or "檻" in str(ev.get("name","")):
            print(" ", ev)
print("-- C_contact stage writes --")
for ev in c_ok.get("stage", []):
    if 20 <= ev.get("t", 0) <= 65:
        print(" ", ev)

print("\n-- C_plus kills (t=20..55s) --")
for ev in c_plus.get("log", []):
    if 20 <= ev.get("t", 0) <= 55 and ev.get("event") == "kill":
        print(" ", ev)

# 2. Check Run 50 real video f=248..325 (t=20.6..36.5s) to count (9,2) 操戈 spawns and trace their path
r50_tel = {}
with open(OUT / "telemetry" / "run50_telemetry_v2.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        val = r.get("est_game_t")
        r50_tel[int(r["frame"])] = float(val) if val not in (None, "", "None") else None

cap = cv2.VideoCapture(str(ROOT / "tmp" / "cc" / "rec" / "run50.mp4"))
# Check every 3 frames from f=248 to f=320 (24 frames -> 4x6) zoomed on (6,1)..(9,5)
frames = list(range(248, 320, 3))[:24]
tiles = []
for fr in frames:
    cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
    ok, img = cap.read()
    crop = img[80:415, 420:795].copy()
    crop = cv2.resize(crop, (300, 268))
    gt = r50_tel.get(fr)
    lbl = f"f={fr} t={gt:.2f}s" if gt is not None else f"f={fr}"
    cv2.putText(crop, lbl, (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (0, 255, 255), 2)
    tiles.append(crop)
cap.release()
cv2.imwrite(str(P4_OUT / "run50_20_36s_caoge_trace.png"), np.vstack([np.hstack(tiles[r*6:(r+1)*6]) for r in range(4)]))
print("Saved run50_20_36s_caoge_trace.png")

# 3. Check ast_マントラ.json full skills & range
with open(ROOT / "tmp" / "cc" / "ast_マントラ.json", encoding="utf-8") as f:
    mantra = json.load(f)
print("\n=== MANTRA FULL RANGE & SKILLS ===")
print("Base range:", mantra.get("range"))
for sk in mantra.get("skills", []):
    lv = sk["levels"][-1]
    print(f"  S{sk['slot']} ({sk['name']}): range={lv.get('range')} | desc={lv.get('description','')[:140]}")
for tl in mantra.get("talents", []):
    print(f"  Talent {tl['index']} ({tl['name']}): {tl['description']}")

# 4. Check g275/battle.py for Wang auto-stone neighbor selection & air slow hack
bp = (G275 / "battle.py").read_text(encoding="utf-8").splitlines()
print("\n=== g275/battle.py: Wang stone auto-placement & slow ===")
for idx, line in enumerate(bp, 1):
    if any(k in line for k in ("paired_slow", "stone_layers", "auto_stone", "0.075", "stone", "neighbor", "adj")):
        if any(k in line for k in ("paired_slow", "stone_layers", "0.075", "0,2", "auto", "def _place_stone", "def stone", "stone_delay")):
            print(f"  L{idx}: {line}")

# 5. Check all film/*/plan.json to see if any past recording used Wang@(2,1) or Mantra@(1,1) or left-edge stones
print("\n=== CHECK PAST RECORDINGS FOR WANG/MANTRA SWAP OR LEFT-EDGE STONES ===")
for p in sorted((ROOT / "tmp" / "cc" / "film").glob("*/plan.json")):
    d = json.load(open(p, encoding="utf-8"))
    ops = [(s.get("id"), s.get("tx"), s.get("ty"), s.get("dir")) for s in d.get("steps", []) if s.get("id") in ("wang", "mantra") or (s.get("op")=="device" and s.get("tx",999) < 400)]
    print(f"  {p.parent.name}: {ops}")
