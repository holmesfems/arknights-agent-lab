"""Phase 4 root-cause check (Tragodia 153s false death, E05b thief range/atk, 0-50s early kills)
and Phase 5 discovery of all unused recordings/logs in tmp/cc/.
"""
import glob
import json
import os
import sys
import cv2

EXP_DIR = os.path.abspath("experiments/2026-12-11_cc-bokusen-shokaku")
OUT_DIR = os.path.join(EXP_DIR, "gemini_review_out")
sys.path.insert(0, EXP_DIR)

import battle  # noqa: E402


def check_phase4_causes():
    # 1. Inspect battle.py for thief ("雲中墨賊") range/atk buff, and check who killed Tragodia/Bagpipe in D02/water8
    with open(os.path.join(EXP_DIR, "battle.py"), encoding="utf-8") as f:
        blines = f.readlines()
    print("=== battle.py mentions of 雲中墨賊 / thief / steal / 挟潮 / 旺財 ===")
    for i, ln in enumerate(blines, 1):
        if any(k in ln for k in ("雲中墨賊", "THIEF", "steal", "stolen", "挟潮", "旺財", "coin", "range")):
            if i < 1200:
                print(f"  L{i:4d}: {ln.rstrip()}")

    # 2. Check exact lethal hits on Bagpipe & Tragodia in D02 and water8, and thief/horse positions in E05 at 116.5s
    for trial, until, targets in [
        ("D02", 160.0, ("バグパイプ", "トラゴーディア")),
        ("water8", 160.0, ("トラゴーディア",)),
        ("E05", 118.0, ("イネス", "トラゴーディア")),
    ]:
        with open(os.path.join(EXP_DIR, "battle_plans", f"{trial}.json"), encoding="utf-8") as f:
            plan = json.load(f)
        res = battle.simulate(plan, until=until, diagnostic=True, samples=(116.5,) if trial == "E05" else (153.5,))
        print(f"\n=== Sim damage received by {targets} in {trial} ===")
        for x in res.get("log", []):
            if x.get("target") in targets or x.get("name") in targets:
                if x.get("event") in ("physical", "arts", "true", "death"):
                    print(" ", x)
        if trial == "E05":
            fr = res["frames"][0]
            print("  [E05 sim @116.5s] ALL 雲中墨賊・蝕 and 挟潮・来:")
            enemies = fr["enemies"].items() if isinstance(fr["enemies"], dict) else enumerate(fr["enemies"])
            for eid, e in enemies:
                if e.get("name") in ("雲中墨賊・蝕", "挟潮・来", "浪裏玄跳"):
                    pos = e.get("pos", [0, 0])
                    dist = ((pos[0]-4.0)**2 + (pos[1]-1.0)**2)**0.5
                    print(f"    id={str(e.get('id', eid)):3s} {e.get('name'):10s} pos=({pos[0]:.2f},{pos[1]:.2f}) d_trago={dist:.2f} hp={round(e.get('hp',0))} stolen={e.get('stolen')} range={e.get('range')}")


def phase5_catalog_unused_recordings():
    """Catalog all recordings in tmp/cc/ and classify them for future out-of-sample validation."""
    used_in_validation = {"water8", "shadow138", "D02", "E05", "E05b", "A04"}
    catalog = {"film_30fps": [], "cc_root_8fps_or_4fps": [], "rec_dir": []}

    # 1. tmp/cc/film/*
    film_root = "tmp/cc/film"
    for d in sorted(os.listdir(film_root)):
        sub = os.path.join(film_root, d)
        if not os.path.isdir(sub):
            continue
        mp4 = os.path.join(sub, "battle.mp4")
        if not os.path.exists(mp4):
            continue
        cap = cv2.VideoCapture(mp4)
        fps = cap.get(cv2.CAP_PROP_FPS)
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.release()
        dur = round(n / fps, 1) if fps > 0 else 0
        has_cuts = os.path.exists(os.path.join(sub, "cuts.csv"))
        has_lr = os.path.exists(os.path.join(sub, "last_run.json"))
        has_plan = os.path.exists(os.path.join(sub, "plan.json"))
        last_t, last_kills, last_err = None, None, ""
        steps = 0
        if has_lr:
            try:
                with open(os.path.join(sub, "last_run.json"), encoding="utf-8") as f:
                    lr = json.load(f)
                if isinstance(lr, list) and lr:
                    steps = len(lr)
                    last_t = lr[-1].get("game_t")
                    last_kills = lr[-1].get("enemies")
                    last_err = str(lr[-1].get("error", ""))[:60]
            except Exception:
                pass
        # Detect plan script / squad type
        plan_ops = []
        if has_plan:
            try:
                with open(os.path.join(sub, "plan.json"), encoding="utf-8") as f:
                    pl = json.load(f)
                # Extract unique step ids or names
                stps = pl.get("steps", []) if isinstance(pl, dict) else []
                plan_ops = [s.get("id") for s in stps[:6]]
            except Exception:
                pass
        catalog["film_30fps"].append({
            "name": d,
            "used": d in used_in_validation,
            "dur_s": dur,
            "frames": n,
            "fps": round(fps, 1),
            "steps": steps,
            "last_game_t": last_t,
            "last_enemies": last_kills,
            "last_err": last_err,
            "has_cuts": has_cuts,
            "has_last_run": has_lr,
        })

    # 2. tmp/cc/*.mp4
    for mp4 in sorted(glob.glob("tmp/cc/*.mp4")):
        base = os.path.splitext(os.path.basename(mp4))[0]
        log_p = mp4 + ".log"
        has_log = os.path.exists(log_p)
        size_mb = round(os.path.getsize(mp4) / 1e6, 1)
        max_kills = None
        last_t = None
        log_lines = 0
        if has_log:
            try:
                with open(log_p, encoding="utf-8", errors="replace") as f:
                    lines = f.readlines()
                log_lines = len(lines)
                for ln in lines:
                    try:
                        obj = json.loads(ln)
                        en = obj.get("enemies")
                        if isinstance(en, list) and en:
                            if max_kills is None or en[0] > max_kills:
                                max_kills = en[0]
                        if obj.get("t") is not None:
                            last_t = obj["t"]
                    except Exception:
                        pass
            except Exception:
                pass
        # Prefix group
        prefix = "".join(ch for ch in base if ch.isalpha())
        catalog["cc_root_8fps_or_4fps"].append({
            "name": base,
            "prefix": prefix,
            "used": base in used_in_validation,
            "size_mb": size_mb,
            "has_log": has_log,
            "log_lines": log_lines,
            "max_kills": max_kills,
            "last_vid_t": last_t,
        })

    # 3. tmp/cc/rec/*.mp4
    for mp4 in sorted(glob.glob("tmp/cc/rec/*.mp4")):
        base = os.path.splitext(os.path.basename(mp4))[0]
        catalog["rec_dir"].append({
            "name": base,
            "size_mb": round(os.path.getsize(mp4) / 1e6, 1),
            "has_log": os.path.exists(mp4 + ".log"),
        })

    out_p = os.path.join(OUT_DIR, "phase5_unused_data_catalog.json")
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)

    print(f"\n=== Phase 5 Catalog Summary ===")
    unused_film = [x for x in catalog["film_30fps"] if not x["used"]]
    print(f"  tmp/cc/film/* (30fps): total={len(catalog['film_30fps'])}, unused={len(unused_film)}")
    for x in unused_film:
        if x["dur_s"] >= 100 or x["steps"] >= 10:
            print(f"    [30fps unused] {x['name']:6s} dur={x['dur_s']:5.1f}s steps={x['steps']:3d} last_gt={str(x['last_game_t']):7s} en={str(x['last_enemies']):10s} err={x['last_err'][:40]}")
    # Group cc_root by prefix
    by_pref = {}
    for x in catalog["cc_root_8fps_or_4fps"]:
        if x["used"]:
            continue
        by_pref.setdefault(x["prefix"], []).append(x)
    print(f"  tmp/cc/*.mp4 (unused): total={sum(len(v) for v in by_pref.values())} across {len(by_pref)} series")
    for pref, items in sorted(by_pref.items(), key=lambda kv: -len(kv[1]))[:20]:
        mk = max((i["max_kills"] for i in items if i["max_kills"] is not None), default=None)
        with_log = sum(1 for i in items if i["has_log"])
        print(f"    series '{pref:12s}': count={len(items):2d}, with_log={with_log:2d}, max_kills={mk}")
    print(f"  tmp/cc/rec/*.mp4: count={len(catalog['rec_dir'])}")


if __name__ == "__main__":
    check_phase4_causes()
    phase5_catalog_unused_recordings()
