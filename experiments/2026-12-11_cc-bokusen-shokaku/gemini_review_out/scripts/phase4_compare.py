"""Phase 4 quantitative comparison: battle_results/validation.json vs Gemini independent observations,
plus full-board projectile check for E05b Tragodia KO (fish vs horse) and water8/D02/seven23 comparison.
"""
import csv
import json
import os
import cv2
import numpy as np

EXP_DIR = "experiments/2026-12-11_cc-bokusen-shokaku"
OUT_DIR = os.path.join(EXP_DIR, "gemini_review_out", "phase4")
os.makedirs(OUT_DIR, exist_ok=True)


def compare_validation_vs_independent():
    with open(os.path.join(EXP_DIR, "battle_results", "validation.json"), encoding="utf-8") as f:
        val = json.load(f)
    with open(os.path.join(EXP_DIR, "gemini_review_out", "dataset", "kill_timelines_comparison.csv"), encoding="utf-8-sig") as f:
        gem_kills = list(csv.DictReader(f))

    print("=== validation.json keys & summary ===")
    for k, v in val.items():
        tl = v.get("timeline", [])
        print(f"  {k:10s}: timeline_pts={len(tl)}, keys={list(v.keys())[:10]}")
        # Find first divergence in kill count (obs[0] vs pred[0])
        first_div = None
        diffs = []
        for t, obs, pred in tl:
            if obs[0] != pred[0]:
                if first_div is None:
                    first_div = (t, obs, pred)
                diffs.append((t, obs[0], pred[0], obs[1], pred[1], obs[2], pred[2]))
        print(f"    first kill div: {first_div}, total kill-mismatch pts={len(diffs)}/{len(tl)}")
        for d in diffs[:6]:
            print(f"      t={d[0]:6.2f}s kill obs={d[1]:2d} pred={d[2]:2d} | dp obs={d[3]:3d} pred={d[4]:3d} | rem obs={d[5]} pred={d[6]}")
        if len(diffs) > 6:
            print("      ...")
            for d in diffs[-4:]:
                print(f"      t={d[0]:6.2f}s kill obs={d[1]:2d} pred={d[2]:2d} | dp obs={d[3]:3d} pred={d[4]:3d} | rem obs={d[5]} pred={d[6]}")

    # Cross-check: for each trial, compare Gemini's exact visual kill time vs validation.json's discrete obs & pred
    print("\n=== Visual exact kill time (Gemini) vs validation.json (obs_log & sim_pred) around 0..170s ===")
    by_trial = {}
    for row in gem_kills:
        by_trial.setdefault(row["trial"], []).append(row)

    for tr in ["water8", "seven23", "D02", "E05"]:
        if tr not in val:
            continue
        tl = val[tr]["timeline"]
        print(f"\n--- {tr} ---")
        # Find predicted kill step times from timeline
        pred_steps = []
        prev_p = -1
        for t, obs, pred in tl:
            if pred[0] != prev_p:
                pred_steps.append((t, prev_p, pred[0], obs[0]))
                prev_p = pred[0]
        obs_steps = []
        prev_o = -1
        for t, obs, pred in tl:
            if obs[0] != prev_o:
                obs_steps.append((t, prev_o, obs[0], pred[0]))
                prev_o = obs[0]

        print("  [Gemini visual exact transitions (gauge_t)]")
        for r in by_trial.get(tr, []):
            if r["transition"] not in ("0/57",):
                print(f"    {r['transition']:9s} at gauge_t={float(r['est_game_t']):6.2f}s (f={r['frame']})")
        print("  [validation.json pred transitions (at discrete log timestamps)]")
        for t, p0, p1, o in pred_steps:
            if p0 >= 0:
                print(f"    pred {p0:2d}->{p1:2d} first seen at log_t={t:6.2f}s (log_obs={o:2d})")


def check_e05b_full_projectile():
    """Verify whether the fatal hit on Tragodia at E05b f=456..459 comes from fish at (3,0) or horse at lower-right."""
    with open(os.path.join(EXP_DIR, "gemini_review_out", "telemetry", "E05b_telemetry_v2.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    cap = cv2.VideoCapture("tmp/cc/film/E05b/battle.mp4")
    # Crop covering BOTH (3,0) fish AND (4,1) Tragodia AND (4,2)-(6,4) horses/enemies: x=500..1180, y=100..620
    frames = [436, 440, 444, 448, 450, 452, 454, 456, 458, 459, 460, 462]
    tile_w, tile_h = 560, 420
    cols = 3
    rcnt = (len(frames) + cols - 1) // cols
    sheet = np.zeros((rcnt * tile_h, cols * tile_w, 3), dtype=np.uint8)
    for k, fi in enumerate(frames):
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, img = cap.read()
        if not ok:
            continue
        crop = img[100:620, 500:1180]
        res = cv2.resize(crop, (tile_w, tile_h), interpolation=cv2.INTER_AREA)
        cv2.rectangle(res, (0, 0), (tile_w, 24), (0, 0, 0), -1)
        cv2.putText(res, f"E05b f={fi} vid={float(rows[fi]['vid_t']):.2f}s gt={rows[fi]['est_game_t']}s",
                    (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        rr, cc = divmod(k, cols)
        sheet[rr*tile_h:(rr+1)*tile_h, cc*tile_w:(cc+1)*tile_w] = res
    cap.release()
    out_p = os.path.join(OUT_DIR, "E05b_fish_vs_horse_projectile_check.png")
    cv2.imwrite(out_p, sheet)
    print(f"\nSaved {out_p}")


if __name__ == "__main__":
    compare_validation_vs_independent()
    check_e05b_full_projectile()
