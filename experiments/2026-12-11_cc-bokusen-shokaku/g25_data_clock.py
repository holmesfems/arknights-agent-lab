"""Offline print clock and HUD checks. Never import recorder or device modules."""
from collections import defaultdict
import csv
from itertools import groupby
import statistics

import cv2
import numpy as np

from g25_data import BASE, CACHE, OUT, read, dump, extract
from gemini_review_out.scripts import video_analyzer as va

GEM = BASE/"gemini_review_out"


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def replay(trial):
    rows = csv_rows(GEM/"telemetry"/f"{trial}_telemetry_v2.csv")
    for r in rows:
        for k in ("frame","in_battle","paused","selected","bar_px","bar_occ"):
            r[k] = int(r[k])
        for k in ("vid_t","bar_dens"):
            r[k] = float(r[k])
    begin, end = va.find_main_battle_segment(rows)
    fps = 30 if trial in ("D02","E05") else 8
    old = [r["est_game_t"] for r in rows]
    prints = va.reconstruct_game_clock(rows, begin, end, fps)
    diffs = [(i,v,r["est_game_t"]) for i,(v,r) in enumerate(zip(old,rows)) if v != str(r["est_game_t"])]
    drift = dict(changed=len(diffs), max_s=max([abs(float(v)-t) for _,v,t in diffs] or [0]))
    return rows, begin, end, prints, drift


def slopes(rows):
    # Estimate speeds from pixel movement, never from est_game_t or speed weights.
    groups = defaultdict(list)
    for (mode,_), seq in groupby(rows, key=lambda r:(r["mode"], None if r["mode"]=="slow" else r["phase"])):
        seg = list(seq)[2:-2]
        if len(seg)<8:
            continue
        a,b = seg[0],seg[-1]
        dt = b["vid_t"] - a["vid_t"]
        if dt < .25 or min(a["bar_px"],b["bar_px"]) < 10:
            continue
        if mode == "slow":
            if dt < 1:
                continue
            phase = "charge_candidate"
        else:
            phase = a["phase"]
            if phase not in ("charge","drain") or any(r["phase"] != phase for r in seg):
                continue
        fit = np.polyfit([r["vid_t"] for r in seg],[r["bar_px"] for r in seg],1)
        groups[mode+"_"+phase].append(round(float(fit[0]),4))
    return {k:dict(n=len(v), median_px_s=statistics.median(v), px_s=v)
            for k,v in sorted(groups.items())}


def synchronize(name, rows):
    cuts = csv_rows(CACHE/"film"/name/"cuts.csv")
    ts = np.array([r["vid_t"] for r in rows])
    points = []
    for step in cuts:
        i = int(np.argmin(abs(ts-float(step["録画秒目安"]))))
        r = rows[i]
        if r["est_game_t"] == "":
            continue
        t = float(step["戦闘秒"])
        points.append(dict(step=step["操作"], frame=i, video_s=r["vid_t"],
                      log_s=t, gauge_s=r["est_game_t"], mode=r["mode"],
                      delta_s=round(r["est_game_t"]-t,3), uncertainty=r["t_err"]))
    offsets = [p["delta_s"] for p in points]
    return dict(n=len(points),median_s=statistics.median(offsets),
                maximum_abs_s=max(map(abs,offsets)), samples=points)


def clock():
    result = {}
    for name in ("D02","E05","water8","shadow138"):
        rows, start, end, prints, drift = replay(name)
        d = dict(csv_replay=drift, prints=prints, slope=slopes(rows[start:end+1]), begin=start, end=end)
        if name in ("D02","E05"):
            d["cuts"] = synchronize(name,rows)
        result[name] = d
    dump(OUT/"clock.json",result)


def aligned():
    # Use the same valid prefix on both clocks. Replace timestamps only, without
    # importing any HUD values into the simulated action stream.
    report = read(OUT/"clock.json")
    for mode in ("log","sync"):
        folder = OUT/mode
        folder.mkdir(exist_ok=True)
        actual = {}
        for label in ("D02","E05"):
            src = CACHE/"film"/label
            plan, obs = extract(src)
            if mode=="sync":
                times = {p["step"]:p["gauge_s"] for p in report[label]["cuts"]["samples"]}
                events = iter(plan["events"])
                for row in read(src/"last_run.json"):
                    if row.get("error"):
                        break
                    if row["op"] in ("deploy","withdraw_token","device","skill","retreat"):
                        event = next(events)
                        assert event["t"] == row["game_t"]
                        event["t"] = times[row["id"]]
                assert next(events,None) is None
                for row in obs["observations"]:
                    row[0] = times[row[1]]
                obs["end"] = obs["last_observed"] = obs["observations"][-1][0]
            dump(folder/f"{label}.json",plan)
            actual[label] = obs
        dump(folder/"observed.json",actual)


if __name__ == "__main__":
    clock()
    aligned()

