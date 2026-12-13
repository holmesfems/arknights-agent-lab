"""Phase 1 independent Run 50 clock verification and visual sheet extraction."""
import csv
import json
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
EV_DIR = os.path.join(OUT, "run50_evidence")
os.makedirs(EV_DIR, exist_ok=True)

VIDEO = "tmp/cc/rec/run50.mp4"
TELEM = os.path.join(OUT, "telemetry/run50_telemetry_v2.csv")
SUMM = os.path.join(OUT, "telemetry/run50_summary_v2.json")

rows = list(csv.DictReader(open(TELEM, encoding="utf-8")))
summ = json.load(open(SUMM, encoding="utf-8"))

print("=== RUN 50 CLOCK CHECK ===")
pes = summ["print_events"]
for idx, pe in enumerate(pes):
    print(f"Print #{pe['print_index']} exp={pe['expected_game_t']}s f={pe['frame']} vid_t={pe['vid_t']}s bar={pe['bar_px']}")
for a, b in zip(pes, pes[1:]):
    f1, f2 = a["frame"], b["frame"]
    m = {}
    for r in rows[f1:f2]:
        m[r["mode"]] = m.get(r["mode"], 0.0) + 0.25
    gt_int = m.get("1x", 0.0) + 2.0 * m.get("2x", 0.0) + 0.2 * m.get("slow", 0.0)
    print(f"  Print {a['print_index']}->{b['print_index']} (f={f1}..{f2}): int_t={gt_int:.2f}s (expected 40.00s) modes={m}")

# Also check battle start to print #1
b_start = summ["summary"]["battle_start_frame"]
f_p1 = pes[0]["frame"]
m0 = {}
for r in rows[b_start:f_p1]:
    m0[r["mode"]] = m0.get(r["mode"], 0.0) + 0.25
gt0 = m0.get("1x", 0.0) + 2.0 * m0.get("2x", 0.0) + 0.2 * m0.get("slow", 0.0)
print(f"  Start->{pes[0]['print_index']} (f={b_start}..{f_p1}): int_t={gt0:.2f}s (expected 20.00s) modes={m0}")

# Check print #8 to battle end
b_end = summ["summary"]["battle_end_frame"]
f_p8 = pes[-1]["frame"]
m_end = {}
for r in rows[f_p8:b_end + 1]:
    m_end[r["mode"]] = m_end.get(r["mode"], 0.0) + 0.25
gt_end = m_end.get("1x", 0.0) + 2.0 * m_end.get("2x", 0.0) + 0.2 * m_end.get("slow", 0.0)
print(f"  Print 8->End (f={f_p8}..{b_end}): int_t={gt_end:.2f}s modes={m_end} end_gt={rows[b_end]['est_game_t']}s")


def save_grid(cap, frame_list, out_path, cols=3, scale=1.0, title_fn=None):
    imgs = []
    for fi in frame_list:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, fr = cap.read()
        if not ok:
            continue
        if scale != 1.0:
            fr = cv2.resize(fr, (int(fr.shape[1] * scale), int(fr.shape[0] * scale)), interpolation=cv2.INTER_AREA)
        r = rows[fi] if fi < len(rows) else {}
        gt = r.get("est_game_t", "")
        vt = r.get("vid_t", "")
        md = r.get("mode", "")
        bp = r.get("bar_px", "")
        lbl = title_fn(fi, r) if title_fn else f"run50 f={fi} vt={vt}s gt={gt}s [{md}] bar={bp}"
        cv2.rectangle(fr, (0, 0), (fr.shape[1], 24), (0, 0, 0), -1)
        cv2.putText(fr, lbl, (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (0, 255, 255), 1, cv2.LINE_AA)
        imgs.append(fr)
    if not imgs:
        return
    h, w = imgs[0].shape[:2]
    rcnt = (len(imgs) + cols - 1) // cols
    canvas = np.zeros((rcnt * h, cols * w, 3), dtype=np.uint8)
    for k, im in enumerate(imgs):
        rr, cc = divmod(k, cols)
        canvas[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = im
    cv2.imwrite(out_path, canvas)
    print(f"Saved {out_path} ({len(imgs)} frames, {canvas.shape[1]}x{canvas.shape[0]})")


cap = cv2.VideoCapture(VIDEO)

# 1. Opening full-res frames: battle start & initial characters (especially '兵'!)
save_grid(cap, [35, 38, 42, 50, 62, 74, 92, 108, 128, 150, 176, 200, 224, 244, 246, 248, 254, 263],
          os.path.join(EV_DIR, "run50_00_opening_0_25s.png"), cols=3, scale=0.75)

# 2. Single full-resolution battle start frame (f=38, 44) so we can see every single tile crystal clear
for fi in [38, 44, 70, 120]:
    cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
    ok, fr = cap.read()
    if ok:
        r = rows[fi]
        cv2.putText(fr, f"run50.mp4 f={fi} gt={r['est_game_t']}s [{r['mode']}]", (8, 442),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2, cv2.LINE_AA)
        cv2.imwrite(os.path.join(EV_DIR, f"run50_full_f{fi:04d}.png"), fr)

# 3. All 8 prints (before, at, after +2.5s)
print_frames = []
for pe in pes:
    pf = pe["frame"]
    print_frames.extend([max(0, pf - 4), pf, min(len(rows) - 1, pf + 10)])
save_grid(cap, print_frames, os.path.join(EV_DIR, "run50_prints_1_to_8.png"), cols=3, scale=0.65)

# 4. Endgame: 270s to victory screen (f=1620..1920)
end_frames = [1620, 1650, 1680, 1714, 1736, 1765, 1795, 1797, 1805, 1825, 1850, 1872, 1875, 1885, 1891, 1892, 1896, 1903, 1906, 1912, 1920]
save_grid(cap, end_frames, os.path.join(EV_DIR, "run50_endgame_270_315s.png"), cols=3, scale=0.70)

cap.release()
