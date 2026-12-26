"""Reconcile the sealed experiment with a fresh comparison and optional local evidence.

All inputs are files. No screen or device is opened. An exact repeat is a check of
determinism, not another trial. Never put recordings or pixel calibrations in Git.
"""
from __future__ import annotations

from argparse import ArgumentParser
from copy import deepcopy
import csv
import json
from pathlib import Path

from diagnose import AFTER, FIRST, as_recorded
from extract import HERE, load, require, write
from field import Field
from replay import verify
from seal import aggregate, check, digest


def deterministic(stats):
    data = deepcopy(stats)
    data.pop("wall_s")
    for arm in data["stats"].values():
        arm.pop("seconds")
    for row in data["rows"]:
        row.pop("seconds")
    return data


def repeat(folder):
    measured, history = aggregate(folder)
    original = load(FIRST/"comparison.json")
    require(deterministic(measured) == deterministic(original), "new comparison differs")
    require(history == load(FIRST/"lineage.json"), "different path through the search")
    frozen = load(FIRST/"manifest.json")["local_study"]
    logs = [k for k in frozen if k.endswith(".jsonl")]
    for k in [*logs,"input.json","coverage.json","settings.json"]:
        require(digest(folder/k)==frozen[k], f"repeated study changed {k}")
    require(load(folder/"winner.json")["best"]==load(FIRST/"winner.json")["best"],"winner mismatch")
    return dict(logs=len(logs), proposals=sum(r["proposals"] for r in measured["rows"]),
                simulations=sum(r["simulations"] for r in measured["rows"]), wall_s=measured["wall_s"])


def measure_local(root, profile):
    import cv2
    import numpy as np
    from PIL import Image
    from chart_board import Board
    from chart_device import screen_reader
    from squad_roster import Roster

    m = load(AFTER/"measurement.json")
    obs = load(HERE/"observed.json")
    notes = load(AFTER/"landmarks.json")
    live = load(AFTER/"run.json")
    first = load(FIRST/"best.chart.json")
    case = Field().case
    board = Board(load(root/"board.json"))
    require(board.stage==first["stage"],"calibration stage")
    require(profile["mumu_index"]==profile["mumu_display_id"]==0,"JP profile")
    reader = screen_reader({"profile":profile},Roster.load(root/"roster/roster.json"))
    for x in (m,obs,notes,live):
        require(x["run_id"]==case["run_id"] and x["battle_id"]==case["battle_id"],"wrong battle")
    folder = root/m["battle_id"]
    clips = {c["clip"]:c for c in m["clips"]}
    bookmarks = load(AFTER/"bookmarks.json")
    require(set(clips)==set(bookmarks),"bookmark index")
    index = [json.loads(s) for s in (root/"steps.jsonl").read_text(encoding="utf8").splitlines()]
    steps = {s["args"]["label"]:s for s in index if s.get("args",{}).get("op")}
    require(sum(c["frames"] for c in clips.values())==m["frames"],"frame count")
    for name, clip in clips.items():
        require(digest(folder/name/"battle.mp4")==clip["video_sha256"],f"{name} recording changed")
        for f, label in bookmarks[name]["highlights"]:
            require(0<=f<clip["frames"] and label,"bad bookmark")
        with (folder/name/"battle.frames.csv").open(encoding="utf8") as stream:
            require(len(list(csv.DictReader(stream)))==clip["frames"],"missing times")
    def read_png(label):
        with Image.open(root/(label+".png")) as im:
            board.check_aspect(*im.size)
            require(im.size == (1600,900), "unexpected resolution")
            return reader(np.array(im.convert("RGB")),True)
    hand = read_png("069")
    require([c["name"] for c in hand["cards"] if c["sure"]] == list(case["units"]), "hand mismatch")
    states = {}
    for label, s in steps.items():
        if s["args"]["op"] in ("place","select") or s["after"]["scene"] != "battle_paused":
            continue
        post = read_png(label)
        item = {k:post[k] for k in ("cost","deploy_left","life","enemies","bar_width")}
        require(all(s["after"][k]==v for k,v in item.items()), "screenshot/log mismatch")
        require(post["life"]==case["start"]["hud_life"] and post["enemies"][1]==case["start"]["total"],
                "loss or wrong HUD")
        states[label] = item
    drags = []
    for name, clip in clips.items():
        if "step" not in clip:
            continue
        row = first["steps"][clip["step"]-1]
        local = steps[name]["args"]
        previous = local["previous"]
        def gesture(directory):
            marks = (folder/directory/"index.jsonl").read_text(encoding="utf8").splitlines()
            return next(m["rel"] for m in map(json.loads,marks) if m["kind"]=="drag")
        px,py = board.locate(row["pos"],"tilted")
        place = gesture(previous)
        x,y,u,v = gesture(name)
        require((x,y)==(px,py)==tuple(place[2:]), "position mismatch")
        face = {(1,0):"right", (-1,0):"left", (0,-1):"up", (0,1):"down"}[sign(u-x),sign(v-y)]
        require(face==row["facing"],"direction mismatch")
        selected = load(folder/steps[previous]["args"]["previous"]/"selected.json")
        require(selected["sure"] and selected["ready"] and selected["name"]==row["name"],"wrong card")
        drags.append(dict(step=clip["step"], clip=name, name=row["name"], pos=row["pos"], facing=face,
                          score=selected["score"], margin=selected["margin"], F=clip["committed_F"]))
    require(len(drags)==len(first["steps"]),"missing gestures")
    pngs = {f"{x:03d}.png":digest(root/f"{x:03d}.png") for x in (6,7,37,39,52,53,69,70,73,75,78,79,80,81,82,83,84,86,87)}
    optional = folder/"run.mp4"
    if optional.exists():
        cap=cv2.VideoCapture(str(optional))
        try:
            require(int(cap.get(cv2.CAP_PROP_FRAME_COUNT))==m["frames"],"combined recording has wrong length")
            require(cap.get(cv2.CAP_PROP_FPS)==30, "combined fps")
        finally:
            cap.release()
    # A trusted human-readable result image is still required; no OCR claim for the victory text.
    return dict(png_sha256=pngs, controls=drags, pauses=states, clips=len(clips), frames=m["frames"],
                min_hand_score=min(c["score"] for c in hand["cards"]),
                min_hand_margin=min(c["margin"] for c in hand["cards"]))


def sign(v):
    return int(v>0)-int(v<0)


def audit(study=None, local=None, profile=None):
    require(not local or profile, "pass the local profile for file-based HUD detection")
    signature = check(FIRST)
    b=Field()
    measurement = load(AFTER/"measurement.json")
    first=load(FIRST/"winner.json")["best"]
    verify(b,FIRST/"best.chart.json",first)
    actual = as_recorded(b,measurement)
    samples = load(AFTER/"diagnosis.json")
    require([a.as_dict() for a in actual] == [{**v,"pos":tuple(v["pos"])} for v in samples["actions"]],
            "measured plan changed")
    report = dict(run_id=b.case["run_id"],battle_id=b.case["battle_id"],plan=signature)
    if study:
        report["repeat"]=repeat(study)
    if local:
        report["local"]=measure_local(local,load(profile))
        evidence=load(AFTER/"audit.json")["local"]
        for key in ("png_sha256", "controls", "pauses", "clips", "frames"):
            require(report["local"][key]==evidence[key], "original evidence differs in "+key)
    return report


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--study",type=Path)
    p.add_argument("--local",type=Path)
    p.add_argument("--profile",type=Path)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    result=audit(a.study,a.local,a.profile)
    if a.out:
        require(not a.out.exists(),"choose a new output path")
        write(a.out,result)
    print(result["plan"],"ok",result.get("repeat",""),result.get("local",{}).get("controls",""))
