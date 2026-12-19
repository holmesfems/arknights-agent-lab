"""Cross-check independent print-gauge game clock against execution logs (cuts.csv & history_*.json)."""
import csv
import json
import os
import numpy as np

EXP_DIR = "experiments/2026-12-11_cc-bokusen-shokaku"
TEL_DIR = os.path.join(EXP_DIR, "gemini_review_out", "telemetry")
CC_DIR = "tmp/cc"


def load_tel(trial):
    with open(os.path.join(TEL_DIR, f"{trial}_telemetry_v2.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check_film_clock(trial):
    rows = load_tel(trial)
    vid_ts = np.array([float(r["vid_t"]) for r in rows])
    cuts_p = os.path.join(CC_DIR, "film", trial, "cuts.csv")
    print(f"\n=== Clock cross-check: {trial} (video gauge clock vs cuts.csv) ===")
    diffs = []
    with open(cuts_p, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                rv = float(row["録画秒目安"])
                lt = float(row["戦闘秒"])
            except Exception:
                continue
            idx = int(np.argmin(np.abs(vid_ts - rv)))
            gt_s = rows[idx]["est_game_t"]
            if not gt_s:
                continue
            gt = float(gt_s)
            diff = gt - lt
            diffs.append(diff)
            if abs(diff) > 0.35 or row["操作"] in ("closure", "ines", "trago", "mantra", "knife", "mountain", "trago_s3", "replace168", "next", "to_horse"):
                print(f"  step={row['操作']:18s} vid={rv:7.2f}s log_t={lt:7.2f}s gauge_t={gt:7.3f}s diff={diff:+6.3f}s kills_log={row['撃破']} dp={row['コスト']} rem={row['残枠']}")
    if diffs:
        arr = np.array(diffs)
        print(f"  Summary ({len(diffs)} steps): median={np.median(arr):+.3f}s, mean={np.mean(arr):+.3f}s, std={np.std(arr):.3f}s, min={np.min(arr):+.3f}s, max={np.max(arr):+.3f}s")


def check_charge_duration_exact(trial):
    """Measure exact pure-1x duration between consecutive prints using mode integration."""
    rows = load_tel(trial)
    with open(os.path.join(TEL_DIR, f"{trial}_summary_v2.json"), encoding="utf-8") as f:
        s = json.load(f)
    pes = s["print_events"]
    print(f"\n=== Inter-print integrated game duration: {trial} ===")
    wmap = {"paused": 0.0, "paused_sel": 0.0, "slow": 0.1, "1x": 1.0, "2x": 2.0, "other": 0.0}
    for k in range(len(pes) - 1):
        f1 = pes[k]["frame"]
        f2 = pes[k + 1]["frame"]
        t1x = 0.0
        tslow = 0.0
        tpause = 0.0
        for i in range(f1, f2):
            dt = float(rows[i + 1]["vid_t"]) - float(rows[i]["vid_t"])
            m = rows[i]["mode"]
            if m == "1x":
                t1x += dt
            elif m == "slow":
                tslow += dt
            elif m in ("paused", "paused_sel"):
                tpause += dt
        est_dur = t1x + 0.1 * tslow
        print(f"  print #{k+1}->{k+2} (f={f1}->{f2}): wall={float(rows[f2]['vid_t'])-float(rows[f1]['vid_t']):6.2f}s | 1x={t1x:6.3f}s slow={tslow:5.2f}s pause={tpause:5.2f}s | est_game_dur={est_dur:6.3f}s")


if __name__ == "__main__":
    for tr in ["D02", "E05"]:
        check_film_clock(tr)
    for tr in ["D02", "E05", "water8", "shadow138"]:
        check_charge_duration_exact(tr)
