"""Measure Closure's normal shot markers and relative gauge drift in G3 films."""
from pathlib import Path
import sys, json
sys.path.insert(0,str(Path.cwd()))
from viewer import panel, recording, simulate, f
import gauge
import cv2
import numpy as np


def detect(samples):
    # Only use bright pixels next to the muzzle. The broad red attack
    # trail and the HP bar overlap later, so retain the leading edge.
    last = -1
    for t,i,count in samples:
        if count >= 10:
            if t-last > .2:
                yield t,i
            last = t


def match(result,releases,mode):
    """Anchor to nearest shot, then preserve order through a continuous burst."""
    used=set()
    prev=None
    for obs in result:
        candidates=[x for x in releases if prev is None or x["t"]>prev[1]]
        if not candidates:break
        x=min(candidates,key=lambda x:abs(x["t"]-obs["t"]))
        if (prev and .65<obs["t"]-prev[0]<1.4
                and abs(candidates[0]["t"]-prev[1]-1)<=1/30+1e-6):
            x=candidates[0]
        elif abs(x["t"]-obs["t"])>=.5:
            continue
        delta=30*(x["t"]-obs["t"])
        if abs(delta)>=30:continue
        used.add(x["t"])
        prev=(obs["t"],x["t"])
        obs[mode]=dict(error_F=round(delta,2),target=x["target"],t=x["t"])
    return len(used)


def measure(k):
    film = f"G3A{k:02d}"
    folder = panel.OUT/film
    clock = [(t,i) for t,i,_ in recording(panel,film) if 30<t<68]
    def read(i):
        im=cv2.imread(str(folder/f"{i}.jpg"))
        if im is None or im.shape[:2] != (540,960):
            raise ValueError(f"Expected 960x540 cache for {film}/{i}")
        return im

    pulses=list(detect((t,i,np.count_nonzero(read(i)[212:231,264:284,2]>210))
                       for t,i in clock))
    result=[]
    # Measurement windows only. No observations are passed into Battle.
    for t,i in pulses:
        if t<31:continue
        offsets=[]
        if t<60: # gauge in forward phase, cycle 1
            for u,j in clock:
                if abs(u-t)<.18:
                    delta=gauge.read_fill(read(j)[:,:,::-1],1)-u
                    if np.isfinite(delta):offsets.append(delta*30)
        result.append(dict(t=t,image=i,
            gauge_minus_log_F=round(float(np.median(offsets)),2) if offsets else None,
            gauge_samples=len(offsets)))
    for mode in ("old","direct-retry","direct-mantra","direct-closure"):
        log=simulate(f.build(k),68,mode)["log"]
        marks=[x for x in log if x.get("name")=="クロージャ" and 31<=x["t"]<68]
        releases=[x for x in marks if x["event"]=="launch"]
        if mode=="old":
            releases=[dict(t=x["launch"],target=x["targets"][0]) for x in marks
                      if x["event"]=="attack" and x["launch"]<68]
        yield mode,dict(launches=len(releases),scheduled_only=mode=="old",
                        paired=match(result,releases,mode),
                        failed=[x["t"] for x in marks if x["event"]=="launch_failed"])
    yield "observations",result


if __name__=="__main__":
    path=Path(sys.argv[1])
    data={f"G3A{k:02d}":dict(measure(k)) for k in (5,3,4)}
    path.write_text(json.dumps(data,indent=1,ensure_ascii=False),"utf8")

