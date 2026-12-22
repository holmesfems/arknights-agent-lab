"""Read and calibrate the Arknights cost bar from either Win32 or MuMu (nemu_ipc).

Usage examples:
  python scripts/cost_bar.py --profile knowledge/profiles/mumu-cn.json
  python scripts/cost_bar.py --profile knowledge/profiles/mumu-cn.json --sample 4 --save-profile knowledge/profiles/mumu-cn.json
  python scripts/cost_bar.py --profile knowledge/profiles/mumu-cn.json --calib tmp/cost_bar_calib.png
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

from ak_backend import GameBackend, crop_relative, open_backend
from ak_window import load_profile, save_profile

# Relative search box inside the active game frame: [x0, y0, x1, y1]
DEFAULT_BAR_BOX_REL = [0.85, 0.79, 0.998, 0.85]
DEFAULT_PX_PER_TICK = 5.33
# A pixel belongs to the bar when min(R, G, B) is above this. A profile whose box holds only the bar
# track can set a lower "cost_bar_threshold", which also reads the bar on dimmed screens.
DEFAULT_BAR_THRESHOLD = 190
MIN_BAR_PX = 3
MIN_BAR_ROWS = 2
# The bar has one flat colour. Only matters for low thresholds: above 190 the spread is at most 65.
MAX_BAR_SPREAD = 65


def measure_cost_bar_array(im: np.ndarray, threshold: int = DEFAULT_BAR_THRESHOLD) -> dict[str, int] | None:
    """Detect the white horizontal cost progress bar inside a cropped RGB image.

    The bar is a filled rectangle: neighbouring rows start and end at the same x. White specks and
    slanted highlights of the map do not, so a candidate needs MIN_BAR_ROWS rows with equal ends.
    Returns dict(row, left, width) or None if no plausible bar is found.
    """
    if im.ndim != 3 or im.shape[2] < 3:
        raise ValueError(f"Expected HxWx3 RGB array, got {im.shape}")
    rgb = im[:, :, :3].astype(np.int16)
    level = rgb.min(axis=2)
    mask = level > threshold

    best: tuple[int, int, int] | None = None
    # Rectangles that reach the previous row: (first row, left, right, row count)
    open_rects: list[tuple[int, int, int, int]] = []
    for y in range(mask.shape[0]):
        xs = np.where(mask[y])[0]
        rects: list[tuple[int, int, int, int]] = []
        for run in np.split(xs, np.where(np.diff(xs) > 2)[0] + 1):
            if len(run) < MIN_BAR_PX:
                continue
            inner = level[y, run[1:-1]]  # the end pixels are blended with the background
            if int(inner.max()) - int(inner.min()) > MAX_BAR_SPREAD:
                continue
            rect = (y, int(run[0]), int(run[-1]) + 1, 1)
            for y0, left, right, n in open_rects:
                # Compare with the first row, so that a slanted edge cannot drift along.
                if abs(rect[1] - left) <= 1 and abs(rect[2] - right) <= 1:
                    rect = (y0, left, right, n + 1)
                    break
            rects.append(rect)
            if rect[3] < MIN_BAR_ROWS:
                continue
            cand = (rect[0], rect[1], rect[2] - rect[1])
            # Prefer the rectangle starting furthest left; break ties by longest width.
            if best is None or (cand[1] < best[1] - 2) or (abs(cand[1] - best[1]) <= 2 and cand[2] > best[2]):
                best = cand
        open_rects = rects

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


def read_cost_bar_from_frame(
    full_arr: np.ndarray,
    bar_box_rel: list[float] = DEFAULT_BAR_BOX_REL,
    px_per_tick: float = DEFAULT_PX_PER_TICK,
    bar_px_at_phase0: float = 0.0,
    threshold: int = DEFAULT_BAR_THRESHOLD,
) -> dict[str, Any] | None:
    sub = crop_relative(full_arr, bar_box_rel)
    m = measure_cost_bar_array(sub, threshold=threshold)
    if m is None:
        return None
    phase_est = (m["width"] - bar_px_at_phase0) / px_per_tick
    return {
        "width": m["width"],
        "phase_est": round(phase_est, 2),
        "left": m["left"],
        "row": m["row"],
        "timestamp": round(time.time(), 3),
    }


def read_cost_bar(
    be: GameBackend,
    bar_box_rel: list[float] = DEFAULT_BAR_BOX_REL,
    px_per_tick: float = DEFAULT_PX_PER_TICK,
    bar_px_at_phase0: float = 0.0,
    threshold: int = DEFAULT_BAR_THRESHOLD,
) -> dict[str, Any] | None:
    sub = be.capture_rel_box(bar_box_rel)
    m = measure_cost_bar_array(sub, threshold=threshold)
    if m is None:
        return None
    phase_est = (m["width"] - bar_px_at_phase0) / px_per_tick
    return {
        "width": m["width"],
        "phase_est": round(phase_est, 2),
        "left": m["left"],
        "row": m["row"],
        "timestamp": round(time.time(), 3),
    }


def save_calibration_overlay(
    be: GameBackend,
    out_path: str | Path,
    bar_box_rel: list[float] = DEFAULT_BAR_BOX_REL,
    threshold: int = DEFAULT_BAR_THRESHOLD,
) -> dict[str, Any]:
    full = be.capture_full()
    h, w = full.shape[:2]
    wide_rel = [
        max(0.0, bar_box_rel[0] - 0.05),
        max(0.0, bar_box_rel[1] - 0.10),
        1.0,
        min(1.0, bar_box_rel[3] + 0.04),
    ]
    wx0, wy0 = int(round(w * wide_rel[0])), int(round(h * wide_rel[1]))
    wide_arr = crop_relative(full, wide_rel)
    bar_arr = crop_relative(full, bar_box_rel)
    found = measure_cost_bar_array(bar_arr, threshold=threshold)

    img = Image.fromarray(wide_arr.astype(np.uint8))
    draw = ImageDraw.Draw(img)
    bx0 = int(round(w * bar_box_rel[0])) - wx0
    by0 = int(round(h * bar_box_rel[1])) - wy0
    bx1 = int(round(w * bar_box_rel[2])) - wx0
    by1 = int(round(h * bar_box_rel[3])) - wy0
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
        "backend": be.describe(),
        "bar_box_rel": bar_box_rel,
        "detected": found,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--profile", help="Path to JSON calibration profile")
    parser.add_argument("--save-profile", help="Write calibration results back to JSON profile")
    parser.add_argument("--backend", choices=["win32", "mumu"], default=None)
    parser.add_argument("--title", default=None, help="Target window title prefix (win32)")
    parser.add_argument("--process", default=None, help="Target process name (win32)")
    parser.add_argument("--use-window-rect", action="store_true")
    parser.add_argument("--mumu-root", default=None)
    parser.add_argument("--mumu-index", type=int, default=None)
    parser.add_argument("--px-per-tick", type=float, default=None)
    parser.add_argument("--phase0-px", type=float, default=None)
    parser.add_argument("--bar-box-rel", help="Override relative bar search box x0,y0,x1,y1")
    parser.add_argument("--threshold", type=int, default=None, help="Override the profile's cost_bar_threshold")
    parser.add_argument("--sample", type=float, help="Sample bar widths for N seconds while running")
    parser.add_argument("--calib", help="Save visual calibration overlay image to path")
    args = parser.parse_args()

    prof = load_profile(args.profile) if args.profile else {}
    cfg = {
        "backend": args.backend or prof.get("backend", "win32"),
        "title": args.title or prof.get("window_title", "アークナイツ"),
        "process": args.process or prof.get("process_name"),
        "use_window_rect": args.use_window_rect or bool(prof.get("use_window_rect", False)),
        "mumu_root": args.mumu_root or prof.get("mumu_root"),
        "dll_path": prof.get("dll_path"),
        "mumu_index": args.mumu_index if args.mumu_index is not None else int(prof.get("mumu_index", 0)),
        "mumu_display_id": int(prof.get("mumu_display_id", 0)),
        "mumu_flip_y": bool(prof.get("mumu_flip_y", True)),
        "mumu_channel_order": prof.get("mumu_channel_order", "RGBA"),
    }
    bar_box_rel = (
        [float(v) for v in args.bar_box_rel.split(",")]
        if args.bar_box_rel
        else prof.get("cost_bar_box_rel", DEFAULT_BAR_BOX_REL)
    )
    threshold = (
        args.threshold if args.threshold is not None else int(prof.get("cost_bar_threshold", DEFAULT_BAR_THRESHOLD))
    )
    px_per_tick = args.px_per_tick or float(prof.get("px_per_tick", DEFAULT_PX_PER_TICK))
    phase0_px = args.phase0_px if args.phase0_px is not None else float(prof.get("bar_px_at_phase0", 0.0))

    with open_backend(cfg) as be:
        if args.calib:
            res = save_calibration_overlay(be, args.calib, bar_box_rel=bar_box_rel, threshold=threshold)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return

        if args.sample:
            widths: list[int] = []
            samples = 0
            t0 = time.perf_counter()
            while time.perf_counter() - t0 < args.sample:
                m = measure_cost_bar_array(be.capture_rel_box(bar_box_rel), threshold=threshold)
                samples += 1
                if m:
                    widths.append(m["width"])
            est = estimate_px_per_tick(widths)
            w, h = be.get_size()
            est["samples_taken"] = samples
            est["window_size"] = [w, h]
            est["bar_box_rel"] = bar_box_rel
            est["backend"] = be.name

            if args.save_profile and est.get("px_per_tick_est"):
                out_prof = dict(prof)
                out_prof["backend"] = cfg["backend"]
                if cfg["backend"] == "win32":
                    out_prof.setdefault("window_title", cfg["title"])
                    if cfg["process"]:
                        out_prof["process_name"] = cfg["process"]
                    out_prof["use_window_rect"] = cfg["use_window_rect"]
                else:
                    if cfg["mumu_root"]:
                        out_prof["mumu_root"] = cfg["mumu_root"]
                    out_prof["mumu_index"] = cfg["mumu_index"]
                out_prof["cost_bar_box_rel"] = bar_box_rel
                out_prof["px_per_tick"] = est["px_per_tick_est"]
                if "width_min" in est:
                    out_prof["bar_px_at_phase0"] = est["width_min"]
                out_prof["calibrated_window_size"] = [w, h]
                save_profile(args.save_profile, out_prof)
                est["saved_profile"] = args.save_profile

            print(json.dumps(est, ensure_ascii=False, indent=2))
            return

        reading = read_cost_bar(
            be,
            bar_box_rel=bar_box_rel,
            px_per_tick=px_per_tick,
            bar_px_at_phase0=phase0_px,
            threshold=threshold,
        )
        if reading is None:
            sys.exit("cost bar not found (not in battle, cost capped at 99, or window covered)")
        print(json.dumps(reading, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
