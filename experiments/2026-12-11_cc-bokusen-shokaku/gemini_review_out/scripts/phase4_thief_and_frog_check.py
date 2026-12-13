"""Verify:
1. Full waypoints of all flying thief routes (7,8,9,17,18,19) in jp-stage.json
2. Where the thief at (5,3) in E05b came from (trace E05 90-107s & E05b 107-116s frames)
3. Exact attacker that kills Tragodia (~153s) and Bagpipe (~150s) in battle.py for D02, water8, seven23
"""
import csv
import json
import os
import sys
import cv2
import numpy as np

EXP_DIR = os.path.abspath("experiments/2026-12-11_cc-bokusen-shokaku")
OUT_DIR = os.path.join(EXP_DIR, "gemini_review_out", "phase4")
sys.path.insert(0, EXP_DIR)

import battle  # noqa: E402


def check_thief_routes():
    with open("tmp/cc/jp-stage.json", encoding="utf-8") as f:
        jp = json.load(f)
    print("=== Flying thief routes (7,8,9,17,18,19) FULL waypoints in playable (x,y) ===")
    for idx in [7, 8, 9, 17, 18, 19]:
        rt = jp["routes"][idx]
        sp = rt["startPosition"]
        ep = rt["endPosition"]
        pts = [f"START({sp['col']-1},{6-sp['row']})"]
        for cp in rt["checkpoints"]:
            tp = cp["type"]
            p = cp["position"]
            if tp == "MOVE":
                pts.append(f"({p['col']-1},{6-p['row']})")
            elif tp == "WAIT_FOR_SECONDS":
                pts.append(f"WAIT({cp['time']}s)")
            else:
                pts.append(f"{tp}({p['col']-1},{6-p['row']})")
        pts.append(f"END({ep['col']-1},{6-ep['row']})")
        print(f"  rt {idx:2d}: " + " -> ".join(pts))

    # Also check ALL spawns of enemy_10169_tjgtsz_2
    with open(os.path.join(EXP_DIR, "lab_data.json"), encoding="utf-8") as f:
        ld = json.load(f)
    print("\n=== lab_data.json spawns for 雲中墨賊・蝕 & 旺財 & 挟潮・来 ===")
    for i, s in enumerate(ld.get("spawns", [])):
        en = ld["enemies"][s["enemy"]]["name"]
        if en in ("雲中墨賊・蝕", "旺財", "挟潮・来"):
            print(f"  id={i:2d} t={s['t']:6.2f}s route={s['route']:2d} {en}")


def check_sim_trago_killers():
    """Find exact wound/attack events that kill Tragodia & Bagpipe in D02/water8/seven23."""
    for trial in ("D02", "water8", "seven23"):
        with open(os.path.join(EXP_DIR, "battle_plans", f"{trial}.json"), encoding="utf-8") as f:
            plan = json.load(f)
        res = battle.simulate(plan, until=160.0, diagnostic=True)
        print(f"\n=== Sim damage log around Tragodia/Bagpipe death in {trial} ===")
        for x in res["log"]:
            t = x.get("t", 0)
            if 148.0 <= t <= 155.0:
                s = json.dumps(x, ensure_ascii=False)
                if any(nm in s for nm in ("トラゴーディア", "バグパイプ", "旺財")):
                    print(" ", s)


def trace_e05_thief_visual():
    """Extract frames from E05 (gt=98..107s) and E05b (gt=107..116s) showing how the thief reached (5,3)."""
    with open(os.path.join(EXP_DIR, "gemini_review_out", "telemetry", "E05_telemetry_v2.csv"), encoding="utf-8") as f:
        r5 = list(csv.DictReader(f))
    with open(os.path.join(EXP_DIR, "gemini_review_out", "telemetry", "E05b_telemetry_v2.csv"), encoding="utf-8") as f:
        r5b = list(csv.DictReader(f))

    # Pick E05 frames around gt=95, 100, 103, 105, 107 and E05b frames around 108, 110, 112, 115
    def pick(rows, gt):
        best = min((r for r in rows if r["est_game_t"] and r["mode"] not in ("paused", "paused_sel")),
                   key=lambda r: abs(float(r["est_game_t"]) - gt))
        return int(best["frame"]), float(best["est_game_t"])

    items = []
    cap5 = cv2.VideoCapture("tmp/cc/film/E05/battle.mp4")
    for g in [90.0, 96.0, 101.0, 104.0, 106.5]:
        fi, gt = pick(r5, g)
        cap5.set(cv2.CAP_PROP_POS_FRAMES, fi)
        _, im = cap5.read()
        items.append((im, f"E05 f={fi} gt={gt:.2f}s"))
    cap5.release()

    cap5b = cv2.VideoCapture("tmp/cc/film/E05b/battle.mp4")
    for g in [108.0, 110.0, 112.0, 115.0]:
        fi, gt = pick(r5b, g)
        cap5b.set(cv2.CAP_PROP_POS_FRAMES, fi)
        _, im = cap5b.read()
        items.append((im, f"E05b f={fi} gt={gt:.2f}s"))
    cap5b.release()

    tw, th = 640, 360
    sheet = np.zeros((3 * th, 3 * tw, 3), dtype=np.uint8)
    for k, (im, lbl) in enumerate(items):
        res = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
        cv2.rectangle(res, (0, 0), (tw, 24), (0, 0, 0), -1)
        cv2.putText(res, lbl, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 1, cv2.LINE_AA)
        rr, cc = divmod(k, 3)
        sheet[rr*th:(rr+1)*th, cc*tw:(cc+1)*tw] = res
    out_p = os.path.join(OUT_DIR, "E05_thief_path_90_115s.png")
    cv2.imwrite(out_p, sheet)
    print(f"\nSaved {out_p}")


if __name__ == "__main__":
    check_thief_routes()
    check_sim_trago_killers()
    trace_e05_thief_visual()
