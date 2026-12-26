"""Retrospective check of paired gourd/caster health changes in the original video.

Only --recordings needs private pixel calibration, NumPy and OpenCV. The mechanics
calculation can be repeated from the portable observations with no device or video.
"""
from __future__ import annotations

from argparse import ArgumentParser
import csv
from pathlib import Path
from statistics import mean, median

from diagnose import AFTER
from extract import HERE, load, require, write
from seal import digest


def measure(image, regions):
    import numpy as np

    def channels(key):
        x, y, xe, ye = regions[key]
        region = image[y:ye,x:xe]
        require(region.shape == (ye-y, xe-x, 3), "invalid measurement region")
        return region.astype(np.int16).transpose(2,0,1)

    b, g, r = channels("caster")
    blue = (b-r>60) & (g-r>25) & (b>100)
    b, g, r = channels("box")
    orange = (r-g>65) & (r>132) & (g-b>10)
    b, g, r = channels("number")
    text = (r>120) & (r-b>80) & (r-g>65)
    return (float(np.median(blue.mean(axis=1))), float(np.median(orange.mean(axis=1))),
            float(text.mean()))


def scan(root, timeline, calibration):
    import cv2

    clips = {c["clip"]: c for c in load(AFTER/"measurement.json")["clips"]}
    selected = calibration["clips"]
    require(set(selected) <= set(clips), "wrong segments")
    require(selected == [k for k in clips if k in selected], "segment order")
    with timeline.open(encoding="utf8") as stream:
        times = list(csv.DictReader(stream))
    rows = []
    for name in selected:
        path = root / name / "battle.mp4"
        require(digest(path)==clips[name]["video_sha256"], "recording has changed")
        points = [r for r in times if r["clip"] == name]
        require(len(points)==clips[name]["frames"], "incomplete timeline")
        cap = cv2.VideoCapture(str(path))
        try:
            for i, pt in enumerate(points):
                ok, image = cap.read()
                require(ok and int(pt["frame"])==i, "frame index mismatch")
                require(list(image.shape[1::-1])==calibration["size"], "unexpected size")
                if pt["scene"]=="battle_running" and pt["speed"]=="1x" and pt["F"]:
                    c,h,num = measure(image, calibration["regions"])
                    rows.append(dict(clip=name, v=i, F=int(pt["F"]), caster=c, box=h, red=num))
        finally:
            cap.release()
    return rows


def detect(rows):
    """Find sustained simultaneous drops, then label by an independent color signal.

    Empty before the first strike, the gourd's full health bar is implicit. Occlusion
    by another red bar can increase its apparent width; keep the last accepted state.
    """
    events = []
    last, box = -20, 1.
    caster = [r["caster"] for r in rows]
    orange = [r["box"] for r in rows]
    for i in range(3,len(rows)-18):
        if i-last < 12 or orange[i] > box-.03:
            continue
        pre, post = median(caster[i-3:i]), median(caster[i:i+3])
        if pre-max(post,caster[i]) < .045:
            continue
        remaining = median(orange[i:i+19])
        if box-remaining < .03 or (not events and remaining < .5):
            continue
        sample = rows[i+8]
        require(sample["clip"] == rows[i]["clip"] and sample["v"] == rows[i]["v"]+8,
                "short window, inspect manually")
        red = sample["red"]
        events.append(dict(clip=rows[i]["clip"],v=rows[i]["v"],F=rows[i]["F"],
                           caster_drop=round(pre-post,6), box_left=round(remaining,6),
                           red_fraction=round(red,6), kind="splash" if red>.05 else "normal"))
        last, box = i, remaining
    return events


def calculate(case, notes, events):
    """Compare hypotheses without changing the candidate list, chart or first model."""
    require(events and len({e["kind"] for e in events})==2, "missing contrast")
    require(all(a["F"]<b["F"] and a["box_left"]>b["box_left"]
                for a,b in zip(events,events[1:])), "nondecreasing gourd health")
    require(events[-1]["box_left"]==0, "last gauge not empty")
    c = case["units"][notes["fit"]["caster"]]
    box = notes["other_observations"]["box"]
    normal = c["atk"]*(1+c["talent"]["atk"])*(1-box["res"]/100)
    amounts = dict(normal=normal, splash=normal*c["skill"]["params"]["atk_scale"])
    observed = notes["other_observations"]["ignition"]["number"]
    require(round(amounts["splash"]) == observed, "skill mismatch")
    groups = {}
    for kind, amount in amounts.items():
        values = [e["caster_drop"] for e in events if e["kind"]==kind]
        groups[kind] = dict(n=len(values),damage=round(amount,4), median_drop=round(median(values),6),
                            median_effective_return=round(median(values)*c["hp"]/amount,5))
    rates = {}
    for rate in [box["talent_scale"],box["override_scale"]]:
        err = [abs(e["caster_drop"]-amounts[e["kind"]]*rate/c["hp"]) for e in events]
        rates[str(rate)] = dict(mean_abs_fraction=round(mean(err),6), worst_fraction=round(max(err),6))
    total, series = 0., []
    for e in events:
        total += amounts[e["kind"]]
        series.append(total)
    before, through = series[-2:]
    # Fixed origin fit. Omit the final overkill because the gauge is clipped at 0.
    hp = sum(x*x for x in series[:-1])/sum(x*(1-e["box_left"]) for x,e in zip(series[:-1],events[:-1]))
    coin = case["enemy_hp_factor"]
    extra = load(AFTER/"diagnosis.json")["fit"]["hp_ratio"]
    check = []
    for size in (case["boxes"][0]["hp"],box["max_hp"],box["max_hp"]*coin,box["max_hp"]*coin*extra):
        residuals = [abs(e["box_left"]-max(0,1-x/size)) for e,x in zip(events,series)]
        check.append(dict(hp=round(size,3), last_hit_matches=before<size<=through,
                          mean_abs_fraction=round(mean(residuals),6), worst_fraction=round(max(residuals),6)))
    # Accounting under the SAME observed hits, not a simulation with the healer removed.
    rate = box["talent_scale"]
    lethal = next((i for i,x in enumerate(series) if x*rate>=c["hp"]),None)
    accounting = dict(caster_hp=c["hp"], effective_rate=rate, total=round(through*rate,2),
                      lethal_rate=round(c["hp"]/through,5),
                      first_lethal_hit=None if lethal is None else lethal+1,
                      first_lethal_F=None if lethal is None else events[lethal]["F"],
                      measured_drops=round(sum(e["caster_drop"] for e in events)*c["hp"],2))
    return dict(groups=groups, return_fit=rates, hp_fit=round(hp,2), fixed_hits_no_heal=accounting,
                before_last=round(before,3), through_last=round(through,3), hp_checks=check)


def analyze(events):
    case = load(HERE/"case.json")
    notes = load(AFTER/"landmarks.json")
    result = calculate(case, notes, events)
    return dict(run_id=case["run_id"], battle_id=case["battle_id"],
                phase="post hoc, same video", events=events, **result)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--recordings", type=Path)
    p.add_argument("--timeline", type=Path)
    p.add_argument("--calibration", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    if a.recordings or a.timeline or a.calibration:
        if not (a.recordings and a.timeline and a.calibration):
            p.error("use --recordings, --timeline and --calibration together")
        events = detect(scan(a.recordings, a.timeline, load(a.calibration)))
    else:
        events = load(AFTER/"reflection.json")["events"]
    result = analyze(events)
    if a.out:
        require(not a.out.exists(), "will not overwrite")
        write(a.out, result)
    else:
        require(result==load(AFTER/"reflection.json"), "reflection diagnostics differ")
    print(result["groups"],result["hp_fit"],result["hp_checks"])
