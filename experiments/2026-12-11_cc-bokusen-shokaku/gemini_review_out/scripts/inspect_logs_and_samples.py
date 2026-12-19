"""Inspect execution logs and extract sample frames from target videos (Phase 1)."""
import json
import os
import cv2

EXP_DIR = "experiments/2026-12-11_cc-bokusen-shokaku"
CC_DIR = "tmp/cc"
OUT_DIR = os.path.join(EXP_DIR, "gemini_review_out")
SAMPLES_DIR = os.path.join(OUT_DIR, "samples")
os.makedirs(SAMPLES_DIR, exist_ok=True)


def inspect_logs():
    for name in ["D02", "E05", "E05b"]:
        base = os.path.join(CC_DIR, "film", name)
        print(f"\n=== film/{name} ===")
        with open(os.path.join(base, "battle.meta.json"), encoding="utf-8") as f:
            print("meta:", json.load(f))
        with open(os.path.join(base, "last_run.json"), encoding="utf-8") as f:
            lr = json.load(f)
        print(f"last_run.json: type={type(lr).__name__}, len={len(lr)}")
        if isinstance(lr, list) and lr:
            for item in lr[:5]:
                print("  first:", json.dumps(item, ensure_ascii=False)[:200])
            print("  ...")
            for item in lr[-5:]:
                print("  last :", json.dumps(item, ensure_ascii=False)[:200])
        # Check cuts.csv
        cuts_p = os.path.join(base, "cuts.csv")
        if os.path.exists(cuts_p):
            with open(cuts_p, encoding="utf-8") as f:
                clines = f.readlines()
            print(f"cuts.csv ({len(clines)} lines):")
            for ln in clines[:8]:
                print("  ", ln.strip())
        # Check battle.frames.csv
        fr_p = os.path.join(base, "battle.frames.csv")
        if os.path.exists(fr_p):
            with open(fr_p, encoding="utf-8") as f:
                flines = f.readlines()
            print(f"battle.frames.csv ({len(flines)} lines): head={flines[:3]} tail={flines[-2:]}")

    for fn in ["water8", "seven23", "D02", "E05"]:
        bp = os.path.join(EXP_DIR, "battle_plans", f"{fn}.json")
        if os.path.exists(bp):
            with open(bp, encoding="utf-8") as f:
                d = json.load(f)
            print(f"\n=== battle_plans/{fn}.json ===")
            print(f"contract={d.get('contract')} loadout={d.get('loadout')} events={len(d.get('events', []))}")
            for ev in d.get("events", []):
                print("  ", json.dumps(ev, ensure_ascii=False))


def extract_sample_frames():
    targets = [
        ("water8", os.path.join(CC_DIR, "water8.mp4"), [80, 400, 1200, 2030, 2044]),
        ("shadow138", os.path.join(CC_DIR, "shadow138.mp4"), [80, 400, 1200, 2100, 2142]),
        ("D02", os.path.join(CC_DIR, "film", "D02", "battle.mp4"), [300, 1500, 4500, 8000, 8850]),
        ("E05", os.path.join(CC_DIR, "film", "E05", "battle.mp4"), [300, 1500, 3500, 5487, 5600]),
        ("E05b", os.path.join(CC_DIR, "film", "E05b", "battle.mp4"), [50, 250, 460, 550]),
    ]
    for name, path, frames in targets:
        cap = cv2.VideoCapture(path)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        for fi in frames:
            if fi >= total:
                continue
            cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
            ok, img = cap.read()
            if ok:
                out = os.path.join(SAMPLES_DIR, f"{name}_f{fi:05d}.png")
                cv2.imwrite(out, img)
                print(f"saved {out} (t={fi/fps:.2f}s)")
        cap.release()


if __name__ == "__main__":
    inspect_logs()
    extract_sample_frames()
