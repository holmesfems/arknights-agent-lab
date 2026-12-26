"""Optional local report of paired observations and predictions. Does not run the game."""
from __future__ import annotations

from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

import cv2

from diagnose import AFTER, FIRST
from extract import HERE, load, require
from field import FPS

VIDEO_FPS = 30


def assemble(root, clips):
    """Stream-copy the shared recording_review.py H.264 files, never the originals."""
    binary = shutil.which("ffmpeg")
    if not binary:
        from imageio_ffmpeg import get_ffmpeg_exe
        binary = get_ffmpeg_exe()
    movie = root/"run.mp4"
    with tempfile.TemporaryDirectory(dir=root) as temp:
        source = Path(temp)/"index.txt"
        with source.open("x", encoding="ascii") as f:
            for name in clips:
                require(name.replace("-", "").isalnum(), "invalid clip")
                require((root/name/"review.mp4").is_file(), "run scripts/recording_review.py first")
                print(f"file '../{name}/review.mp4'",file=f)
        subprocess.run([binary,"-nostdin","-n","-loglevel","error","-f","concat","-safe","0",
                        "-i",str(source),"-map","0:v:0","-an","-c:v","copy","-movflags","+faststart",str(movie)],
                       cwd=root, check=True, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))


def report_data(root, timeline):
    measurement = load(AFTER/"measurement.json")
    notes = load(AFTER/"landmarks.json")
    diagnostics = load(AFTER/"diagnosis.json")["variants"]
    original = load(FIRST/"prediction.json")
    plan = load(FIRST/"best.chart.json")
    clips = {c["clip"]:c for c in measurement["clips"]}
    require((root/"run.mp4").exists(), "run.mp4 missing, use --assemble after recording_review.py")
    cap = cv2.VideoCapture(str(root/"run.mp4"))
    try:
        require(cap.isOpened() and int(cap.get(cv2.CAP_PROP_FRAME_COUNT))==measurement["frames"],
                "combined frame count differs")
        require(cap.get(cv2.CAP_PROP_FPS)==VIDEO_FPS, "bad movie clock")
    finally:
        cap.release()
    offsets = {}
    marks, points = [], []
    with timeline.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            name = row["clip"]
            offset=offsets.setdefault(name, len(points))
            require(len(points)==offset+int(row["frame"]), "timeline order")
            points.append(int(row["F"]) if row["F"] else None)
    require(list(offsets)==list(clips) and len(points)==measurement["frames"], "incomplete timeline")
    last = measurement["count_changes"][-1]
    end = offsets[last["clip"]]+last["frame"]
    # No battle clock during loading or the end banner.
    for i in range(end+1,len(points)):
        points[i]=None
    def mark(label, name, index):
        frame = offsets[name]+index
        require(0<=index<clips[name]["frames"],"bookmark out of bounds")
        marks.append(dict(label=label,clip=name,v=index,frame=frame,F=points[frame]))
    f=notes["fences"][-1]["first_wound"]
    mark("右柵で最初の被弾光",f["clip"],f["v"])
    for name, clip in clips.items():
        if "step" in clip:
            a=plan["steps"][clip["step"]-1]
            mark(a["name"]+"配置",name,clip["committed_frame"])
    mark("術師の初撃着弾",notes["fit"]["first_landing_clip"],notes["fit"]["first_landing_v"])
    for key,legend in (("ignition","範囲ダメージ"),("heal","グムの回復 +519")):
        e=notes["other_observations"][key]
        mark(legend,e["clip"],e["v"])
    e=notes["other_observations"]["box"]
    mark("右下のひょうたん消失",e["clip"],e["absent_v"])
    for item in measurement["count_changes"]:
        mark(f'進捗 {item["kills"]}/{item["total"]}',item["clip"],item["frame"])
    marks.sort(key=lambda m:m["frame"])
    hits = load(AFTER/"reflection.json")
    require(hits["run_id"]==measurement["run_id"] and hits["battle_id"]==measurement["battle_id"],
            "reflection study differs")
    impact_marks = []
    for event in hits["events"]:
        name, i = event["clip"], event["v"]
        frame = offsets[name]+i
        require(0<=i<clips[name]["frames"] and points[frame]==event["F"], "bad impact frame")
        kind = "範囲" if event["kind"]=="splash" else "通常"
        label = f'{kind}　術師 −{100*event["caster_drop"]:.1f}%'
        impact_marks.append(dict(label=label,clip=name,v=i,frame=frame,F=event["F"],
                                 remaining=event["box_left"]))
    def line(key):
        return [[r["model"],r["count"]] for r in diagnostics[key]["hud"]]
    # Draw every model transition, including counts the device skipped. Emit only
    # waves in the fixed 17 counter; statue summons are retained by the simulator.
    import diagnose
    from combat import Combat
    from field import Field
    b = Field()
    actions = diagnose.as_recorded(b,measurement)
    fit = diagnose.calibrate(b,actions,notes)
    mode = diagnose.Mode(True,True,True,True)
    ratio = fit["hp_ratio"]
    b2=diagnose.adjusted(b,notes,fit,mode,enemy_factor=ratio,box_factor=ratio*b.case["enemy_hp_factor"])
    observed = Combat(b,actions).run()
    scaled = diagnose.DiagnosticCombat(b2,actions,fit,mode).run()
    def steps(result):
        ticks = [e["F"] for e in result["resolved"] if e["route"]>=0]
        return [[v,i+1] for i,v in enumerate(ticks)]
    models=[steps(original),steps(observed),steps(scaled)]
    actual=[[x["F"],x["kills"]] for x in measurement["count_changes"]]
    for i,key in ((1,"as_recorded"),(2,"scaled")):
        require([models[i][k-1] for _,k in actual]==line(key),"projection mismatch")
    return dict(stage=plan["stage"],run=measurement["run_id"],battle=measurement["battle_id"],
                hz=FPS,fps=VIDEO_FPS,clock=points,offsets=offsets,end=end,actual=actual,models=models,
                marks=marks, impacts=impact_marks, no_heal=hits["fixed_hits_no_heal"])


def render(data):
    template=(HERE/"review.html").read_text(encoding="utf8")
    return template.replace("/*DATA*/",json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c"))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("timeline",type=Path)
    p.add_argument("--assemble",action="store_true")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    root=a.root.resolve()
    if a.assemble:
        assemble(root,[c["clip"] for c in load(AFTER/"measurement.json")["clips"]])
    path=a.out or root/"timeline.html"
    require(path.resolve().parent==root,"keep the local page beside run.mp4")
    data=report_data(root,a.timeline)
    with path.open("x",encoding="utf8") as stream:
        stream.write(render(data))
    print(path,len(data["marks"]),"markers")
