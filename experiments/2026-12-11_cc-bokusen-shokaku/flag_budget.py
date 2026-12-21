"""Estimate Saileach's placement time from the paused 920 DP display.

Use the 920-points recovery and Closure rules in seven_sim. At 291.5 s Wang
returns five DP. The separate 306.8 s income may be absent, so report both
cases. The real placement must always wait for the observed DP counter.
"""
import numpy as np

from seven_sim import Recovery, spend


def progress_px(frame):
    """Count the white run on the left of the 150-pixel natural DP meter."""
    if frame.shape[:2] != (900, 1600):
        return None
    bright = frame[676:680, 1450:1600, :3].min(axis=2).mean(axis=0) > 180
    if (bright[1:] & ~bright[:-1]).any():
        return None
    return int(bright.sum())


def estimate(cost, bar, px, *, followup=None):
    """Try one stone at the current instant and optionally reserve the third.

    Times are in game seconds. Use a small margin for the bar display, and
    leave 1.25 s before the 310.83 s flag for the skill and pause inputs.
    """
    if (not isinstance(cost, int) or cost < 0 or not isinstance(bar, (float, int))
            or not 272.9 <= bar <= 280.7 or px is None or not 0 <= px <= 150):
        return None
    phase = max(0, (px - 2) * 800 // 150)
    rec = Recovery(round(bar * 100), phase)
    d = spend(cost, 2)
    result = {"pre": cost, "after": d, "px": px, "fits": False}
    if followup is not None:
        at = round(followup * 100)
        if not rec.at + 400 <= at <= 28070:
            return result
        d = rec.advance(d, at)
        result["before_third"] = d
        if d < 0:
            return result
        d = spend(d, 2)
    d = rec.advance(d, 29151) + 5
    d = rec.advance(d, 30110)
    result["dp301"] = d
    if d < 0:
        return result
    d = rec.advance(d, 30680)
    result["dp306_with_income"] = d + 5
    by_flag = rec.advance(d, 30958)
    result.update(dp309_without_income=by_flag, dp309_with_income=by_flag + 5,
                  fits=by_flag + 5 >= 15)
    return result
