"""Read and calibrate the Arknights cost bar directly from the screen.

Evolved from arknights-fk/scripts/cost_bar_screen.py:
- Uses ak_window.py (client rect aware + process/title targeting)
- Estimates px_per_tick automatically during --sample calibration
- Saves visual debug overlays with --calib
- Supports JSON profile load/save for consistent measurements across sessions

Usage examples:
  python scripts/cost_bar.py --profile knowledge/profiles/default.json
  python scripts/cost_bar.py --sample 3 --save-profile knowledge/profiles/default.json
  python scripts/cost_bar.py --calib tmp/cost_bar_calib.png
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from ak_window import (
    WindowInfo,
    find_window,
    grab_bbox,
    load_profile,
    rel_box_to_screen,
    save_profile,
)

# Relative search box inside the active game rect: [x0, y0, x1, y1]
DEFAULT_BAR_BOX_REL = [0.85, 0.79, 0.998, 0.85]
DEFAULT_PX_PER_TICK = 5.33


def measure_cost_bar_array(im: np.ndarray, threshold: int = 190) -> dict[str, int] | None:
    """Detect the white horizontal cost progress bar inside a cropped RGB image.

    Returns dict(row, left, width) or None if no plausible bar is found.
    """
    if im.ndim != 3 or im.shape[2] < 3:
        raise ValueError(f"Expected HxWx3 RGB array, got {im.shape}")
    rgb = im[:, :, :3].astype(np.int16)
    mask = rgb.min(axis=2) > threshold

    best: tuple[int, int, int] | None = None
    for y in range(mask.shape[0]):
        xs = np.where(mask[y])[0]
        if len(xs) < 3:
            continue
        run = np.split(xs, np.where(np.diff(xs) > 2)[0] + 1)[0]
        cand = (int(y), int(run[0]), int(run[-1] + 1 - run[0]))
        # Prefer the run starting furthest left; break ties by longest width.
        if best is None or (cand[1] < best[1] - 2) or (abs(cand[1] - best[1]) <= 2 and cand[2] > best[2]):
            best = cand

    if best is None:
        return None
    return {"row": best[0], "left": best[1], "width": best[2]}


def estimate_px_per_tick(widths: list[int]) -> dict[str, Any]:
    """Estimate px_per_tick and min/max widths from sampled cost bar widths."""
    uniq = sorted({int(w) for w in widths if w > 0})
    if len(uniq) < 2:
        return {"distinct_widths": uniq, "px_per_tick_est": None, "method": "insufficient_samples"}

    diffs = [b - a for a, b in zip(uniq, uniq[1:]) if b - a > 0]
    counts = Counter(diffs)
    # Smallest diffs that appear frequently correspond to 1-tick steps.
    min_diff = min(diffs)
    small_diffs = [d for d in diffs if d <= min_diff * 1.6]
    step_est = float(np.mean(small_diffs)) if small_diffs else float(min_diff)

    span = uniq[-1] - uniq[0]
    span_px_per_tick = span / 29.0 if span >= step_est * 20 else None

    return {
        "distinct_widths": uniq,
        "count": len(uniq),
        "width_min": uniq[0],
        "width_max": uniq[-1],
        "diff_histogram": dict(sorted(counts.items())),
        "step_est_from_diffs": round(step_est, 3),
        "px_per_tick_est": round(span_px_per_tick if span_px_per_tick is not None else step_est, 3),
        "method": "span_over_29" if span_px_per_tick is not None else "mean_small_diffs",
    }


def compute_tick_delta(
    before_width: int,
    after_width: int,
    px_per_tick: float,
    bar_px_at_phase0: float = 0.0,
) -> dict[str, Any]:
    """Estimate elapsed game ticks between two cost bar readings (handles 29->0 wrap)."""
    if px_per_tick <= 0:
        raise ValueError("px_per_tick must be positive")
    p_before = (before_width - bar_px_at_phase0) / px_per_tick
    p_after = (after_width - bar_px_at_phase0) / px_per_tick
    delta_px = after_width - before_width

    wrapped = False
    if p_after < p_before - 10.0:
        wrapped = True
        delta_ticks = (p_after + 30.0) - p_before
    else:
        delta_ticks = p_after - p_before

    return {
        "delta_px": int(delta_px),
        "phase_before": round(p_before, 2),
        "phase_after": round(p_after, 2),
        "delta_ticks_est": round(delta_ticks, 2),
        "wrapped": wrapped,
    }


def read_cost_bar(
    win: WindowInfo,
    bar_box_rel: list[float] = DEFAULT_BAR_BOX_REL,
    px_per_tick: float = DEFAULT_PX_PER_TICK,
    bar_px_at_phase0: float = 0.0,
    use_window_rect: bool = False,
    threshold: int = 190,
) -> dict[str, Any] | None:
    rect = win.active_rect(use_window_rect=use_window_rect)
    bbox = rel_box_to_screen(rect, bar_box_rel)
    arr = grab_bbox(bbox)
    m = measure_cost_bar_array(arr, threshold=threshold)
    if m is None:
        return None
    phase_est = (m["width"] - bar_px_at_phase0) / px_per_tick
    return {
        "width": m["width"],
        "phase_est": round(phase_est, 2),
        "left": m["left"],
        "row": m["row"],
        "bbox": list(bbox),
        "timestamp": round(time.time(), 3),
    }


def save_calibration_overlay(
    win: WindowInfo,
    out_path: str | Path,
    bar_box_rel: list[float] = DEFAULT_BAR_BOX_REL,
    use_window_rect: bool = False,
    threshold: int = 190,
) -> dict[str, Any]:
    rect = win.active_rect(use_window_rect=use_window_rect)
    wide_rel = [max(0.0, bar_box_rel[0] - 0.05), max(0.0, bar_box_rel[1] - 0.10), 1.0, min(1.0, bar_box_rel[3] + 0.04)]
    wide_bbox = rel_box_to_screen(rect, wide_rel)
    bar_bbox = rel_box_to_screen(rect, bar_box_rel)

    wide_arr = grab_bbox(wide_bbox)
    bar_arr = grab_bbox(bar_bbox)
    found = measure_cost_bar_array(bar_arr, threshold=threshold)

    img = Image.fromarray(wide_arr.astype(np.uint8))
    draw = ImageDraw.Draw(img)
    ox, oy = wide_bbox[0], wide_bbox[1]
    bx0, by0, bx1, by1 = bar_bbox[0] - ox, bar_bbox[1] - oy, bar_bbox[2] - ox, bar_bbox[3] - oy
    draw.rectangle([bx0, by0, bx1, by1], outline=(255, 220, 0), width=2)

    if found:
        ly = by0 + found["row"]
        lx0 = bx0 + found["left"]
        lx1 = lx0 + found["width"]
        draw.line([(lx0, ly), (lx1, ly)], fill=(0, 255, 80), width=2)

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return {
        "saved": str(out),
        "active_rect": rect,
        "bar_box_rel": bar_box_rel,
        "bar_bbox": list(bar_bbox),
        "detected": found,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--profile", help="Path to JSON calibration profile")
    parser.add_argument("--save-profile", help="Write calibration results back to JSON profile")
    parser.add_argument("--title", default=None, help="Target window title prefix")
    parser.add_argument("--process", default=None, help="Target process name (e.g. crosvm.exe)")
    parser.add_argument("--use-window-rect", action="store_true")
    parser.add_argument("--px-per-tick", type=float, default=None)
    parser.add_argument("--phase0-px", type=float, default=None)
    parser.add_argument("--bar-box-rel", help="Override relative bar search box x0,y0,x1,y1")
    parser.add_argument("--threshold", type=int, default=190)
    parser.add_argument("--sample", type=float, help="Sample bar widths for N seconds while running")
    parser.add_argument("--calib", help="Save visual calibration overlay image to path")
    args = parser.parse_args()

    prof = load_profile(args.profile) if args.profile else {}
    title = args.title or prof.get("window_title", "アークナイツ")
    process = args.process or prof.get("process_name")
    use_win_rect = args.use_window_rect or bool(prof.get("use_window_rect", False))
    bar_box_rel = (
        [float(v) for v in args.bar_box_rel.split(",")]
        if args.bar_box_rel
        else prof.get("cost_bar_box_rel", DEFAULT_BAR_BOX_REL)
    )
    px_per_tick = args.px_per_tick or float(prof.get("px_per_tick", DEFAULT_PX_PER_TICK))
    phase0_px = args.phase0_px if args.phase0_px is not None else float(prof.get("bar_px_at_phase0", 0.0))

    win = find_window(title_prefix=title, process_name=process)

    if args.calib:
        res = save_calibration_overlay(
            win,
            args.calib,
            bar_box_rel=bar_box_rel,
            use_window_rect=use_win_rect,
            threshold=args.threshold,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    if args.sample:
        rect = win.active_rect(use_window_rect=use_win_rect)
        bbox = rel_box_to_screen(rect, bar_box_rel)
        widths: list[int] = []
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < args.sample:
            m = measure_cost_bar_array(grab_bbox(bbox), threshold=args.threshold)
            if m:
                widths.append(m["width"])
        est = estimate_px_per_tick(widths)
        est["window_size"] = [rect[2] - rect[0], rect[3] - rect[1]]
        est["bar_box_rel"] = bar_box_rel

        if args.save_profile and est.get("px_per_tick_est"):
            out_prof = dict(prof)
            out_prof.setdefault("window_title", title)
            if process:
                out_prof["process_name"] = process
            out_prof["use_window_rect"] = use_win_rect
            out_prof["cost_bar_box_rel"] = bar_box_rel
            out_prof["px_per_tick"] = est["px_per_tick_est"]
            if "width_min" in est:
                out_prof["bar_px_at_phase0"] = est["width_min"]
            out_prof["calibrated_window_size"] = est["window_size"]
            save_profile(args.save_profile, out_prof)
            est["saved_profile"] = args.save_profile

        print(json.dumps(est, ensure_ascii=False, indent=2))
        return

    reading = read_cost_bar(
        win,
        bar_box_rel=bar_box_rel,
        px_per_tick=px_per_tick,
        bar_px_at_phase0=phase0_px,
        use_window_rect=use_win_rect,
        threshold=args.threshold,
    )
    if reading is None:
        sys.exit("cost bar not found (not in battle, cost capped at 99, or window covered)")
    print(json.dumps(reading, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
