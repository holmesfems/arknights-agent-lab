"""Re-read local BattleRecording segments. Never connects, taps or sends images anywhere.

Reconstruct the unchanged 1x sections. Use the cost digits plus the fractional bar
before saturation, and the observed running intervals thereafter. The recorder's
zero-based indices are deliberately never added to the game clock.
"""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import cv2

from extract import HERE, load, require, write
from field import FPS
sys.path.insert(0, str(HERE.parents[1]/"scripts"))
from battle_clock import RunClock, game_rate
from chart_device import bar_width, clock_config
from state_detect import detect_state


def digest(p):
    with p.open("rb") as f:
        return sha256(f.read()).hexdigest()


def from_dp(state, width, spent, case, cfg):
    dp = state.get("cost")
    if dp is None or dp >= case["cap"] or width is None:
        return None
    # A zero-width visible bar can also mean a masked first tick.
    frac = 0 if not width else round((width-cfg["px0"])/cfg["px_per_tick"])
    return (dp + spent - case["start"]["cost"])*FPS + frac


def first_stable(rows, predicate, n=3):
    for i, v in enumerate(rows[:len(rows)-n+1]):
        if predicate(v) and all(predicate(r) for r in rows[i+1:i+n]):
            return v
    return None


def read_clip(folder, case, profile, spent):
    meta = load(folder/"battle.meta.json")
    marks = [json.loads(line) for line in (folder/"index.jsonl").read_text(encoding="utf8").splitlines()]
    with (folder/"battle.frames.csv").open(encoding="utf8") as f:
        times = [float(r["elapsed_sec"]) for r in csv.DictReader(f)]
    require(len(times) == meta["written"] and not meta["writer_error"], "recording error")
    require(all(b >= a for a, b in zip(times, times[1:])), "backward wall clock")
    cfg = clock_config({"profile":profile})
    origin = next((m for m in marks if "F0" in m), None)
    confirm = next((m for m in marks if m["kind"]=="drag" and m["label"].startswith("向き")), None)
    if origin is not None:
        require(origin["spent"] == spent, "spending drift")
    clock, rows = RunClock(), []
    cap = cv2.VideoCapture(str(folder/"battle.mp4"))
    try:
        for i, time in enumerate(times):
            ok, frame = cap.read()
            require(ok, "movie truncated")
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            s = detect_state(rgb, profile, with_cards=False)
            width = bar_width(rgb, cfg["bar"]) if s.get("cost") is not None else None
            charge = 0
            if confirm and s.get("deploy_left") == marks[-1].get("deploy_left"):
                charge = marks[0]["cost"] - marks[-1]["cost"]
            bar = from_dp(s, width, spent+charge, case, cfg)
            clock.update(time, game_rate(s))
            wall = origin["F0"]+round(FPS*clock.raw) if origin is not None else None
            game = bar
            if wall is not None and (bar is None or abs(wall-bar) > 5):
                game = wall
            if origin is None and confirm is None and not s.get("speed"):
                game = None
            done, total = s.get("enemies") or (None, None)
            rows.append(dict(clip=folder.name, frame=i, wall_s=time, F=game, bar_F=bar, run_F=wall,
                             cost=s.get("cost"), width=width, kills=done, total=total, life=s.get("life"),
                             slots=s.get("deploy_left"), scene=s["scene"], speed=s.get("speed")))
        require(not cap.read()[0], "extra frames")
    finally:
        cap.release()
    valid = [r for r in rows if r["run_F"] is not None and r["bar_F"] is not None and r["speed"]=="1x"]
    record = dict(clip=folder.name, frames=len(rows), dropped=meta["dropped"],
                  gap_s=meta["max_gap_sec"], video_sha256=digest(folder/"battle.mp4"),
                  clock_check_frames=len(valid),
                  worst_disagreement_F=max((abs(r["run_F"]-r["bar_F"]) for r in valid), default=None))
    if origin:
        start = first_stable(rows, lambda r:r["scene"]=="battle_running" and r["speed"]=="1x")
        require(start, "no running frames")
        record.update(start_frame=start["frame"], start_F=origin["F0"], target_F=origin["target"])
        stop = next((m for m in marks if m["label"]=="停止要求"), None)
        if stop:
            paused = first_stable(rows[start["frame"]+1:], lambda r:r["scene"]=="battle_paused")
            require(paused, "pause not confirmed")
            record.update(request_F=stop["F"], paused_frame=paused["frame"], paused_F=paused["F"],
                          cost=paused["cost"], kills=paused["kills"], life=paused["life"], slots=paused["slots"])
    if confirm:
        delta = marks[0]["cost"]-marks[-1]["cost"]
        applied = first_stable(rows,lambda r:r["slots"]==marks[0]["deploy_left"]-1 and r["cost"]==marks[-1]["cost"])
        require(delta > 0 and applied and applied["F"]==confirm["F"], "deploy not verified")
        record.update(step=confirm["step"], action=confirm["label"], committed_F=applied["F"],
                      gesture_start_frame=min(range(len(times)), key=lambda i:abs(times[i]-confirm["wall_s"])),
                      committed_frame=applied["frame"], spent=delta,
                      slots=applied["slots"], cost=applied["cost"], life=applied["life"])
        spent += delta
    return rows, record, spent


def scan(root, out, profile):
    cv2.setNumThreads(2)
    case = load(HERE/"case.json")
    require(case["dp_s"] == 1, "this analysis assumes one DP/s")
    out.mkdir(exist_ok=False, parents=True)
    clips, events, spent, k = [], [], 0, 0
    folders = sorted(p.parent for p in root.glob("*/battle.meta.json"))
    require(folders, "no recordings found")
    with (out/"timeline.csv").open("x", newline="", encoding="utf-8") as f:
        writer = None
        for folder in folders:
            rows, rec, spent = read_clip(folder, case, profile, spent)
            if writer is None:
                writer = csv.DictWriter(f, fieldnames=rows[0])
                writer.writeheader()
            writer.writerows(rows)
            clips.append(rec)
            for i, row in enumerate(rows[:-2]):
                if (row["F"] is not None and row["kills"] is not None and
                        k < row["kills"] <= case["start"]["total"] and
                        all(r["kills"] == row["kills"] and r["total"] == case["start"]["total"]
                            for r in rows[i:i+3])):
                    k = row["kills"]
                    events.append({key:row[key] for key in ("clip","frame","wall_s","F","kills","total","life")})
            print(folder.name, len(rows), events[-1] if events else "-", flush=True)
    require(k == case["start"]["total"], "no complete count found")
    data = dict(run_id=case["run_id"], battle_id=case["battle_id"], frames=sum(c["frames"] for c in clips),
                dropped=sum(c["dropped"] for c in clips), clips=clips, count_changes=events)
    write(out/"measurement.json", data)
    return data


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path, help="per-battle folder containing the original clip folders")
    p.add_argument("output", type=Path)
    p.add_argument("--profile", required=True, type=Path)
    args=p.parse_args()
    scan(args.root, args.output, load(args.profile))
