"""Phase 4 deep diagnostic:
1. Run battle.simulate() with proper samples tuple for D02, E05, water8, seven23
2. Trace exact projectile trajectory into Tragodia (4,1) at E05b f=438..459 via frame-difference overlay!
"""
import json
import os
import sys
import cv2
import numpy as np

EXP_DIR = os.path.abspath("experiments/2026-12-11_cc-bokusen-shokaku")
OUT_DIR = os.path.join(EXP_DIR, "gemini_review_out", "phase4")
os.makedirs(OUT_DIR, exist_ok=True)
sys.path.insert(0, EXP_DIR)

import battle  # noqa: E402


def iter_vals(obj):
    if isinstance(obj, dict):
        return list(obj.values())
    if isinstance(obj, list):
        return obj
    return []


def inspect_sim_runs():
    configs = [
        ("D02", 172.0, (20.0, 34.7, 35.4, 41.1, 42.9, 100.0, 140.0, 150.0, 155.0, 159.4, 168.0)),
        ("E05", 120.0, (20.0, 34.7, 98.5, 99.6, 105.0, 114.0, 116.5, 117.8)),
        ("water8", 165.0, (20.0, 34.7, 140.0, 148.0, 153.5, 155.6, 156.7, 160.8)),
        ("seven23", 160.0, (20.0, 34.7, 140.0, 150.9, 153.0, 157.1)),
    ]
    all_out = {}
    for trial, until, smps in configs:
        plan_p = os.path.join(EXP_DIR, "battle_plans", f"{trial}.json")
        with open(plan_p, encoding="utf-8") as f:
            plan = json.load(f)
        res = battle.simulate(plan, until=until, diagnostic=True, samples=smps)
        print(f"\n================ SIM: {trial} (until={until}) ================")
        m = res.get("metrics") or {}
        print("  metrics:", json.dumps(m, ensure_ascii=False))
        print("  errors:", res.get("errors", []))

        log = res.get("log", [])
        kills = [x for x in log if x.get("event") == "kill"]
        deaths = [x for x in log if x.get("event") == "death"]
        leaks = [x for x in log if x.get("event") == "leak"]
        print(f"  kills ({len(kills)}):")
        for k in kills:
            print(f"    t={k.get('t'):6.2f} id={k.get('id')} name={k.get('name')} by={k.get('by') or k.get('source')} pos={k.get('pos')}")
        print(f"  deaths ({len(deaths)}):")
        for d in deaths:
            print(f"    t={d.get('t'):6.2f} {d}")
        print(f"  leaks ({len(leaks)}):")
        for lk in leaks:
            print(f"    t={lk.get('t'):6.2f} {lk}")

        # Stage events
        sevs = res.get("stage_events", [])
        if sevs:
            print(f"  stage_events ({len(sevs)}) sample[0]:", sevs[0])
            for x in sevs:
                s = json.dumps(x, ensure_ascii=False)
                if any(k in s for k in ("wall", "steal", "surface", "dive", "extract", "write")) and x.get("t", 0) >= 85:
                    print("    sev:", s)

        # Sampled frames
        for fr in res.get("frames", []):
            ft = fr.get("t")
            enemies = iter_vals(fr.get("enemies"))
            allies = iter_vals(fr.get("allies"))
            if trial == "D02" and ft in (34.7, 150.0, 155.0, 159.4, 168.0):
                print(f"  [D02 @{ft}s] kills={fr.get('kills')} dp={fr.get('dp')} walls={fr.get('stage', {}).get('walls')}")
                for e in enemies:
                    if not isinstance(e, dict):
                        continue
                    pos = e.get("pos") or [0, 0]
                    if (ft == 34.7 and pos[0] < 6) or (ft > 100 and pos[1] <= 2.5 and pos[0] <= 7.5):
                        print(f"    e#{e.get('id')} {e.get('name')} pos=({pos[0]:.2f},{pos[1]:.2f}) hp={round(e.get('hp',0))} hid={e.get('hidden')}")
            if trial == "E05" and ft in (99.6, 116.5):
                print(f"  [E05 @{ft}s] kills={fr.get('kills')} allies={[(a.get('name'), a.get('pos'), round(a.get('hp',0))) for a in allies if isinstance(a, dict)]}")
                for e in enemies:
                    if not isinstance(e, dict):
                        continue
                    pos = e.get("pos") or [0, 0]
                    d = ((pos[0]-4.0)**2 + (pos[1]-1.0)**2)**0.5
                    if d <= 3.5:
                        print(f"    e#{e.get('id')} {e.get('name')} pos=({pos[0]:.2f},{pos[1]:.2f}) d_trago={d:.2f} hp={round(e.get('hp',0))} hid={e.get('hidden')}")
            if trial == "water8" and ft in (148.0, 153.5, 155.6, 156.7, 160.8):
                print(f"  [water8 @{ft}s] kills={fr.get('kills')} walls={fr.get('stage', {}).get('walls')} allies={[(a.get('name'), a.get('pos'), round(a.get('hp',0))) for a in allies if isinstance(a, dict)]}")
                for e in enemies:
                    if not isinstance(e, dict):
                        continue
                    pos = e.get("pos") or [0, 0]
                    if pos[1] <= 2.5 and pos[0] <= 7.5:
                        print(f"    e#{e.get('id')} {e.get('name')} pos=({pos[0]:.2f},{pos[1]:.2f}) hp={round(e.get('hp',0))} hid={e.get('hidden')}")
        all_out[trial] = {"kills": kills, "deaths": deaths, "leaks": leaks, "errors": res.get("errors", [])}

    with open(os.path.join(OUT_DIR, "sim_events_extracted.json"), "w", encoding="utf-8") as f:
        json.dump(all_out, f, ensure_ascii=False, indent=2)


def trace_e05b_projectile_diff():
    """Create consecutive 2-frame difference visualization for E05b f=442..458 to locate exact attacker."""
    cap = cv2.VideoCapture("tmp/cc/film/E05b/battle.mp4")
    frames = {}
    for fi in range(436, 461):
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, img = cap.read()
        if ok:
            frames[fi] = img[120:620, 520:1200]
    cap.release()

    picks = [442, 444, 446, 448, 450, 452, 454, 456, 458]
    tw, th = 560, 412
    sheet = np.zeros((3 * th, 3 * tw, 3), dtype=np.uint8)
    for k, fi in enumerate(picks):
        cur = frames[fi].astype(np.float32)
        prv = frames[fi - 2].astype(np.float32)
        diff = np.mean(np.abs(cur - prv), axis=2)
        vis = frames[fi].copy()
        mask = diff > 38
        vis[mask] = (vis[mask].astype(np.float32) * 0.4 + np.array([0, 255, 255], dtype=np.float32) * 0.6).astype(np.uint8)
        res = cv2.resize(vis, (tw, th), interpolation=cv2.INTER_AREA)
        cv2.rectangle(res, (0, 0), (tw, 24), (0, 0, 0), -1)
        cv2.putText(res, f"E05b f={fi} (yellow=2f diff>38)", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (0, 255, 255), 1, cv2.LINE_AA)
        rr, cc = divmod(k, 3)
        sheet[rr*th:(rr+1)*th, cc*tw:(cc+1)*tw] = res
    out_p = os.path.join(OUT_DIR, "E05b_projectile_diff_trace.png")
    cv2.imwrite(out_p, sheet)
    print(f"\nSaved {out_p}")


if __name__ == "__main__":
    inspect_sim_runs()
    trace_e05b_projectile_diff()
