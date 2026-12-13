"""Inventory of real gameplay recordings, logs, and official stage data (Phase 1)."""
import glob
import json
import os
import cv2

EXP_DIR = "experiments/2026-12-11_cc-bokusen-shokaku"
CC_DIR = "tmp/cc"


def check_jp_stage():
    path = os.path.join(CC_DIR, "jp-stage.json")
    with open(path, encoding="utf-8") as f:
        jp = json.load(f)
    print("=== jp-stage.json ===")
    print("keys:", list(jp.keys()))
    md = jp.get("mapData", {})
    m = md.get("map", [])
    print(f"mapData: {len(m)} rows x {len(m[0]) if m else 0} cols, tiles={len(md.get('tiles', []))}")
    print("enemyDbRefs:", [(e.get("id"), e.get("level")) for e in jp.get("enemyDbRefs", [])])
    print("routes:", len(jp.get("routes", [])), "extraRoutes:", len(jp.get("extraRoutes", [])))
    print("branches:", list(jp.get("branches", {}).keys()))
    waves = jp.get("waves", [])
    total_actions = sum(
        len(frag.get("actions", []))
        for w in waves
        for frag in w.get("fragments", [])
    )
    print(f"waves: {len(waves)}, total actions: {total_actions}")


def check_targets():
    print("\n=== Target recordings & logs ===")
    # Check water8, shadow138, sevenprobe
    for name in ["water8", "shadow138", "sevenprobe"]:
        mp4 = os.path.join(CC_DIR, f"{name}.mp4")
        log = os.path.join(CC_DIR, f"{name}.mp4.log")
        if os.path.exists(mp4):
            cap = cv2.VideoCapture(mp4)
            w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.release()
            print(f"[mp4] {name}: {w}x{h} fps={fps:.2f} frames={n} dur={n/fps:.2f}s")
        if os.path.exists(log):
            with open(log, encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
            print(f"  [log] {len(lines)} lines")
            print("    head:", "".join(lines[:4]).strip().replace("\n", " | "))
            print("    tail:", "".join(lines[-4:]).strip().replace("\n", " | "))

    # Check film directories
    print("\n=== tmp/cc/film/* summary ===")
    film_root = os.path.join(CC_DIR, "film")
    for d in sorted(os.listdir(film_root)):
        sub = os.path.join(film_root, d)
        if not os.path.isdir(sub):
            continue
        mp4 = os.path.join(sub, "battle.mp4")
        meta_p = os.path.join(sub, "battle.meta.json")
        lr_p = os.path.join(sub, "last_run.json")
        dur_s = "-"
        frames = 0
        fps = 0
        if os.path.exists(mp4):
            cap = cv2.VideoCapture(mp4)
            fps = cap.get(cv2.CAP_PROP_FPS)
            frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.release()
            dur_s = f"{frames/fps:.1f}s" if fps > 0 else "?"
        err = ""
        last_t = None
        last_enemies = None
        steps_n = 0
        if os.path.exists(lr_p):
            try:
                with open(lr_p, encoding="utf-8") as f:
                    lr = json.load(f)
                if isinstance(lr, dict):
                    err = str(lr.get("error", ""))[:60]
                    res = lr.get("results", [])
                    steps_n = len(res)
                    if res:
                        last_r = res[-1]
                        last_t = last_r.get("game_t")
                        last_enemies = last_r.get("enemies")
                    elif "final" in lr and isinstance(lr["final"], dict):
                        last_t = lr["final"].get("game_t")
                        last_enemies = lr["final"].get("enemies")
            except Exception as exc:
                err = f"parse_err:{exc}"
        print(f"  {d:6s} frames={frames:5d} ({dur_s:6s} @{fps:4.1f}fps) steps={steps_n:3d} last_t={str(last_t):7s} enemies={str(last_enemies):10s} err={err}")


def check_seven23_source():
    print("\n=== Searching source of seven23 & water8 ===")
    for fn in ["history_seven23.json", "history_water8.json", "battle_plans/seven23.json", "battle_plans/water8.json", "battle_plans/D02.json", "battle_plans/E05.json"]:
        p = os.path.join(EXP_DIR, fn)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            print(f"  {fn}: keys={list(d.keys())[:10]}")

    # Search tmp/cc/seven/*.json for source 2cebd26192d8b057 or enemies [23, 57]
    matches = []
    for jp in sorted(glob.glob(os.path.join(CC_DIR, "seven", "*.json"))):
        try:
            with open(jp, encoding="utf-8") as f:
                txt = f.read()
            if "157.09" in txt or "2cebd26192d8b057" in txt:
                matches.append(jp)
        except Exception:
            pass
    print("  tmp/cc/seven matches for 157.09/2cebd26192d8b057:", matches)

    # Also check shadow138.json or similar in tmp/cc
    for pat in ["*shadow138*", "*water8*", "*seven23*"]:
        found = glob.glob(os.path.join(CC_DIR, "**", pat), recursive=True)
        print(f"  glob {pat}: {found}")


if __name__ == "__main__":
    check_jp_stage()
    check_targets()
    check_seven23_source()
