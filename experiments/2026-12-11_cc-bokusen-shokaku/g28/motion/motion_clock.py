"""Game-time alignment of R7's unpaused JPG cache with play.py's input log."""
from bisect import bisect_left
import csv
import json

def elapsed_selected(row):
    if row["op"]=="skill" and (row.get("condition") or {}).get("skill_ready"):
        return row.get("waited",0)
    if row["op"]=="retreat":
        return row.get("selected_ms",0)/1000
    return 0

def align(rows, wall, frames):
    if any(r.get("speed") not in (None,"1x") for r in rows):
        raise ValueError("Expected 1x replay with optional selected-unit waits")
    clock=[]
    for a,b in zip(rows,rows[1:]):
        start=b.get("gauge_s",a["game_t"])
        end=b["game_t"]
        if end<=start or end<=a["game_t"]:continue
        lo,hi=(bisect_left(frames,bisect_left(wall,r["wall_s"])) for r in (a,b))
        groups=[]
        for i in frames[lo:hi]:
            if not groups or i>groups[-1][-1]+2:groups.append([])
            groups[-1].append(i)
        if not groups:continue
        # As in R7, drop flashes and do not stretch failed runs across pauses.
        segment=max(groups,key=len)
        wait=elapsed_selected(b)
        scale=1
        duration=wall[segment[-1]]-wall[segment[0]]
        if wait>0 and (duration>end-start or abs(duration-wait)<.08):
            # select_unit accounts for 0.11s separately, then wait_condition
            # or the timed withdrawal runs at 0.2x. Preserve short recordings.
            scale=.2
            start=max(start,end-scale*wait)
        for i in segment:
            t=round(start+(wall[i]-wall[segment[0]])*scale,5)
            if t>end+1e-6:break
            if not clock or t>clock[-1][0]:clock.append([t,i,wall[i]])
    if not clock:raise ValueError("No running frames")
    return clock

def recording(panel,film):
    src=panel.FILM/film
    folder=panel.OUT/film
    rows=[json.loads(line) for line in (src/"index.jsonl").read_text("utf-8-sig").splitlines()]
    with (src/"battle.frames.csv").open(encoding="utf-8-sig") as stream:
        wall=[float(row["elapsed_sec"]) for row in csv.DictReader(stream)]
    frames=sorted(int(p.stem) for p in folder.glob("*.jpg") if p.stem.isdigit() and int(p.stem)<len(wall))
    return align(rows,wall,frames)
