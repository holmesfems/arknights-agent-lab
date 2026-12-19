"""Estimate normal release phase assuming readiness at S2 exit. G3A05 only."""
import json, sys
from pathlib import Path
from closure_clock import simulate, f, recording, panel, detect, np, cv2


def measure(k):
    film=f"G3A{k:02d}"
    log=simulate(f.build(k),36,"direct-mantra")["log"]
    end=next(x["t"] for x in log if x["event"]=="end" and x["name"]=="クロージャ")
    def count(i):
        frame=cv2.imread(str(panel.OUT/film/f"{i}.jpg"))
        if frame is None or frame.shape[:2]!=(540,960):
            raise ValueError(i)
        return np.count_nonzero(frame[209:231,252:287,2]>210)
    events=list(detect((t,i,count(i)) for t,i,_ in recording(panel,film) if end-17<t<end+4))
    # One second base interval. Do not infer missed attacks from the order of labels.
    phases=[(t-end)%1*30 for t,i in events if t>end]
    if len(phases)<3:raise ValueError("Insufficient markers")
    return dict(film=film,source="video marker relative to simulated S2 end; hypothesis",
                end=end,events=events,hz=30,frames=round(float(np.median(phases))))


if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(measure(5),indent=1),"utf8")

