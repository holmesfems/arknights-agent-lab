"""Measure scripts/battle_clock.py against the red gauge of this stage (used only as the answer key).

    python clock_check.py ../../tmp/cc/film/own57003/battle.mp4
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "scripts")]
import gauge  # noqa: E402
from ak_window import load_profile  # noqa: E402
from battle_clock import BattleClock, from_battle_start, load_marks, video_states, watchable  # noqa: E402


def check(video):
    plain, marked = BattleClock(), BattleClock(marks=load_marks(HERE / "spawn_marks.json"))
    rows = []
    for t, st, rgb in from_battle_start(video_states(Path(video), load_profile(str(HERE.parents[1] / "knowledge/profiles/mumu-cn.json")))):
        plain.update(t, st)
        marked.update(t, st, marked.marks.energies(rgb) if watchable(st) else None)
        if plain.lost or marked.lost:
            break
        cycle = round((plain.time + 18 - 19) / 40)
        rows.append([plain.time, plain.err, marked.time, marked.err, gauge.read_fill(rgb, cycle)])
    a = np.array(rows)
    phase = (a[:, 0] + 18) % 40
    own_minus_gauge = a[:, 0] - a[:, 4]
    ok = np.flatnonzero((phase > 1.5) & (phase < 36.5) & (abs(own_minus_gauge) < 4))
    # Own count minus gauge changes slowly: a rolling median drops single misreadings of the gauge.
    d = own_minus_gauge[ok]
    med = np.array([np.median(d[max(0, i - 20):i + 21]) for i in range(len(d))])
    truth = a[:, 0] - np.interp(np.arange(len(a)), ok, med)
    out = {"video": Path(video).parent.name, "seconds": round(float(truth[-1]), 1), "stopped": marked.reason, "fixes": len(marked.fixes)}
    for name, c in (("count_only", 0), ("with_marks", 2)):
        e = abs(a[:, c] - truth)
        out[name] = {"max_s": round(float(e.max()), 2), "p95_s": round(float(np.percentile(e, 95)), 2),
                     "inside_stated_error": round(float((e <= a[:, c + 1]).mean()), 3)}
    return out


if __name__ == "__main__":
    print(json.dumps(check(sys.argv[1]), ensure_ascii=False))
