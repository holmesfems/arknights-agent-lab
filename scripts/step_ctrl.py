"""Atomic pseudo-turn-based step controller for Arknights.

Bundles low-latency Win32 input sequences ("unpause -> short wait -> re-pause")
with before/after cost-bar telemetry and cropped screenshots into a single CLI
invocation so an LLM agent only makes decisions while the game is safely paused.

Usage examples:
  python scripts/step_ctrl.py preview-ui --profile knowledge/profiles/template.json --out tmp/ui_preview.png
  python scripts/step_ctrl.py step --profile knowledge/profiles/default.json --wait-ms 35 --save-dir tmp/step1
  python scripts/step_ctrl.py pause-action --profile knowledge/profiles/default.json --rx 0.52 --ry 0.34 --save-dir tmp/sel
  python scripts/step_ctrl.py click-observe --profile knowledge/profiles/default.json --button speed_btn --save-dir tmp/spd
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from ak_window import (
    WindowInfo,
    click_screen,
    find_window,
    grab_bbox,
    is_point_owned_by,
    load_profile,
    precise_sleep_ms,
    rel_box_to_screen,
    rel_to_screen,
    save_image,
)
from cost_bar import (
    DEFAULT_BAR_BOX_REL,
    DEFAULT_PX_PER_TICK,
    compute_tick_delta,
    read_cost_bar,
)

# Typical 16:9 battle HUD coordinates (ratios of client rect).
# Always verify with `preview-ui` and override in your environment profile.
DEFAULT_BUTTONS: dict[str, list[float]] = {
    "pause_btn": [0.945, 0.065],
    "speed_btn": [0.875, 0.065],
    "manual_btn": [0.805, 0.065],
    "unstuck_spot": [0.500, 0.025],
}


def resolve_config(args: argparse.Namespace) -> dict[str, Any]:
    prof = load_profile(args.profile) if getattr(args, "profile", None) else {}
    buttons = dict(DEFAULT_BUTTONS)
    buttons.update(prof.get("buttons", {}))
    return {
        "title": getattr(args, "title", None) or prof.get("window_title", "アークナイツ"),
        "process": getattr(args, "process", None) or prof.get("process_name"),
        "use_window_rect": bool(getattr(args, "use_window_rect", False) or prof.get("use_window_rect", False)),
        "cost_bar_box_rel": prof.get("cost_bar_box_rel", DEFAULT_BAR_BOX_REL),
        "px_per_tick": float(prof.get("px_per_tick", DEFAULT_PX_PER_TICK)),
        "bar_px_at_phase0": float(prof.get("bar_px_at_phase0", 0.0)),
        "buttons": buttons,
        "hold_ms": float(prof.get("click_hold_ms", 18.0)),
    }


def parse_named_crop(spec: str) -> tuple[str, list[float]]:
    if "=" in spec:
        name, box_str = spec.split("=", 1)
    else:
        name, box_str = "crop", spec
    vals = [float(v) for v in box_str.split(",")]
    if len(vals) != 4:
        raise argparse.ArgumentTypeError(f"Invalid crop spec {spec!r}; expected [name=]x0,y0,x1,y1")
    return name, vals


def capture_bundle(
    win: WindowInfo,
    cfg: dict[str, Any],
    save_dir: Path | None,
    prefix: str,
    crops: list[tuple[str, list[float]]],
    save_full: bool = True,
) -> tuple[dict[str, Any], np.ndarray | None]:
    rect = win.active_rect(use_window_rect=cfg["use_window_rect"])
    bar = read_cost_bar(
        win,
        bar_box_rel=cfg["cost_bar_box_rel"],
        px_per_tick=cfg["px_per_tick"],
        bar_px_at_phase0=cfg["bar_px_at_phase0"],
        use_window_rect=cfg["use_window_rect"],
    )
    files: dict[str, str] = {}
    full_arr: np.ndarray | None = None

    if save_dir is not None or crops:
        full_arr = grab_bbox(tuple(rect))
        if save_dir is not None and save_full:
            files["full"] = str(save_image(full_arr, save_dir / f"{prefix}_full.png"))
        h, w = full_arr.shape[:2]
        for idx, (name, rel) in enumerate(crops):
            x0 = max(0, min(w, int(round(w * rel[0]))))
            y0 = max(0, min(h, int(round(h * rel[1]))))
            x1 = max(x0 + 1, min(w, int(round(w * rel[2]))))
            y1 = max(y0 + 1, min(h, int(round(h * rel[3]))))
            sub = full_arr[y0:y1, x0:x1]
            if save_dir is not None:
                tag = f"{prefix}_{name}" if name != "crop" or len(crops) == 1 else f"{prefix}_crop{idx}"
                files[name if name not in files else f"{name}_{idx}"] = str(save_image(sub, save_dir / f"{tag}.png"))

    return {"cost_bar": bar, "files": files}, full_arr


def frame_diff_mean(a: np.ndarray | None, b: np.ndarray | None) -> float | None:
    if a is None or b is None or a.shape != b.shape:
        return None
    diff = np.abs(a.astype(np.int16) - b.astype(np.int16)).mean()
    return round(float(diff), 3)


def maybe_unstuck(win: WindowInfo, cfg: dict[str, Any], force: bool) -> dict[str, Any]:
    rect = win.active_rect(use_window_rect=cfg["use_window_rect"])
    rx, ry = cfg["buttons"]["unstuck_spot"]
    ux, uy = rel_to_screen(rect, rx, ry)
    res = click_screen(ux, uy, hold_ms=cfg["hold_ms"], target=win, verify_overlay=not force)
    precise_sleep_ms(30.0)
    return res


def cmd_preview_ui(args: argparse.Namespace, cfg: dict[str, Any], win: WindowInfo) -> None:
    rect = win.active_rect(use_window_rect=cfg["use_window_rect"])
    arr = grab_bbox(tuple(rect))
    img = Image.fromarray(arr.astype(np.uint8))
    draw = ImageDraw.Draw(img)
    w, h = img.size

    # Draw cost bar search box
    bx0, by0, bx1, by1 = cfg["cost_bar_box_rel"]
    draw.rectangle([int(w * bx0), int(h * by0), int(w * bx1), int(h * by1)], outline=(255, 220, 0), width=3)
    draw.text((int(w * bx0) + 4, max(0, int(h * by0) - 18)), "cost_bar_box", fill=(255, 220, 0))

    # Draw button markers
    palette = [(0, 255, 120), (80, 200, 255), (255, 120, 80), (220, 140, 255)]
    for i, (name, (rx, ry)) in enumerate(cfg["buttons"].items()):
        color = palette[i % len(palette)]
        px, py = int(round(w * rx)), int(round(h * ry))
        r = 12
        draw.ellipse([px - r, py - r, px + r, py + r], outline=color, width=3)
        draw.line([(px - r - 4, py), (px + r + 4, py)], fill=color, width=2)
        draw.line([(px, py - r - 4), (px, py + r + 4)], fill=color, width=2)
        draw.text((px + r + 4, max(0, py - 8)), f"{name} ({rx:.3f},{ry:.3f})", fill=color)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    print(
        json.dumps(
            {
                "saved": str(out_path),
                "window": win.title,
                "process": win.process_name,
                "active_rect": rect,
                "buttons": cfg["buttons"],
                "cost_bar_box_rel": cfg["cost_bar_box_rel"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def cmd_step(args: argparse.Namespace, cfg: dict[str, Any], win: WindowInfo) -> None:
    rect = win.active_rect(use_window_rect=cfg["use_window_rect"])
    prx, pry = cfg["buttons"]["pause_btn"]
    px, py = rel_to_screen(rect, prx, pry)
    crops = [parse_named_crop(s) for s in (args.crop or [])]
    save_dir = Path(args.save_dir) if args.save_dir else None

    if args.dry_run:
        ok, hit = is_point_owned_by(px, py, win)
        before, _ = capture_bundle(win, cfg, save_dir, "dryrun", crops, save_full=not args.no_full)
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "pause_point": [px, py],
                    "overlay_ok": ok,
                    "overlay_hit": hit,
                    "observation": before,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    before, arr_before = capture_bundle(win, cfg, save_dir, "before", crops, save_full=not args.no_full)
    if args.unstuck:
        maybe_unstuck(win, cfg, force=args.force)

    t0 = time.perf_counter()
    click_screen(px, py, hold_ms=args.hold_ms, target=win, verify_overlay=not args.force)
    precise_sleep_ms(args.wait_ms)
    click_screen(px, py, hold_ms=args.hold_ms, target=win, verify_overlay=not args.force)
    action_ms = (time.perf_counter() - t0) * 1000.0

    precise_sleep_ms(args.settle_ms)
    after, arr_after = capture_bundle(win, cfg, save_dir, "after", crops, save_full=not args.no_full)

    delta = None
    if before["cost_bar"] and after["cost_bar"]:
        delta = compute_tick_delta(
            before["cost_bar"]["width"],
            after["cost_bar"]["width"],
            px_per_tick=cfg["px_per_tick"],
            bar_px_at_phase0=cfg["bar_px_at_phase0"],
        )

    out = {
        "action": "step",
        "wait_ms": args.wait_ms,
        "actual_action_ms": round(action_ms, 2),
        "before": before,
        "after": after,
        "delta": delta,
        "frame_diff_mean": frame_diff_mean(arr_before, arr_after),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_pause_action(args: argparse.Namespace, cfg: dict[str, Any], win: WindowInfo) -> None:
    """Unpause -> click target coordinate (e.g. deployed operator) -> re-pause in one batch."""
    rect = win.active_rect(use_window_rect=cfg["use_window_rect"])
    prx, pry = cfg["buttons"]["pause_btn"]
    px, py = rel_to_screen(rect, prx, pry)
    tx, ty = rel_to_screen(rect, args.rx, args.ry)
    crops = [parse_named_crop(s) for s in (args.crop or [])]
    save_dir = Path(args.save_dir) if args.save_dir else None

    if args.dry_run:
        ok_p, hit_p = is_point_owned_by(px, py, win)
        ok_t, hit_t = is_point_owned_by(tx, ty, win)
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "pause_point": [px, py],
                    "target_point": [tx, ty],
                    "pause_overlay_ok": ok_p,
                    "target_overlay_ok": ok_t,
                    "hits": {"pause": hit_p, "target": hit_t},
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    before, arr_before = capture_bundle(win, cfg, save_dir, "before", crops, save_full=not args.no_full)
    if args.unstuck:
        maybe_unstuck(win, cfg, force=args.force)

    t0 = time.perf_counter()
    click_screen(px, py, hold_ms=args.hold_ms, target=win, verify_overlay=not args.force)
    precise_sleep_ms(args.pre_wait_ms)
    click_screen(tx, ty, hold_ms=args.hold_ms, target=win, verify_overlay=not args.force)
    precise_sleep_ms(args.post_wait_ms)
    click_screen(px, py, hold_ms=args.hold_ms, target=win, verify_overlay=not args.force)
    action_ms = (time.perf_counter() - t0) * 1000.0

    precise_sleep_ms(args.settle_ms)
    after, arr_after = capture_bundle(win, cfg, save_dir, "after", crops, save_full=not args.no_full)

    delta = None
    if before["cost_bar"] and after["cost_bar"]:
        delta = compute_tick_delta(
            before["cost_bar"]["width"],
            after["cost_bar"]["width"],
            px_per_tick=cfg["px_per_tick"],
            bar_px_at_phase0=cfg["bar_px_at_phase0"],
        )

    print(
        json.dumps(
            {
                "action": "pause_action",
                "target_rel": [args.rx, args.ry],
                "target_screen": [tx, ty],
                "actual_action_ms": round(action_ms, 2),
                "before": before,
                "after": after,
                "delta": delta,
                "frame_diff_mean": frame_diff_mean(arr_before, arr_after),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def cmd_click_observe(args: argparse.Namespace, cfg: dict[str, Any], win: WindowInfo) -> None:
    rect = win.active_rect(use_window_rect=cfg["use_window_rect"])
    if args.button:
        if args.button not in cfg["buttons"]:
            sys.exit(f"Unknown button {args.button!r}; available: {sorted(cfg['buttons'])}")
        rx, ry = cfg["buttons"][args.button]
    else:
        if args.rx is None or args.ry is None:
            sys.exit("Specify either --button NAME or both --rx and --ry")
        rx, ry = args.rx, args.ry

    tx, ty = rel_to_screen(rect, rx, ry)
    crops = [parse_named_crop(s) for s in (args.crop or [])]
    save_dir = Path(args.save_dir) if args.save_dir else None

    if args.dry_run:
        ok, hit = is_point_owned_by(tx, ty, win)
        print(json.dumps({"dry_run": True, "point": [tx, ty], "overlay_ok": ok, "hit": hit}, ensure_ascii=False, indent=2))
        return

    if args.unstuck:
        maybe_unstuck(win, cfg, force=args.force)

    click_screen(tx, ty, hold_ms=args.hold_ms, target=win, verify_overlay=not args.force)
    precise_sleep_ms(args.settle_ms)
    obs, _ = capture_bundle(win, cfg, save_dir, "after", crops, save_full=not args.no_full)
    print(
        json.dumps(
            {
                "action": "click_observe",
                "button": args.button,
                "target_rel": [rx, ry],
                "target_screen": [tx, ty],
                "after": obs,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def _add_common_obs_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("--save-dir", help="Directory to save before/after screenshots")
    p.add_argument("--crop", action="append", help="Relative crop [name=]x0,y0,x1,y1 (repeatable)")
    p.add_argument("--no-full", action="store_true", help="Skip saving full window screenshots when crops are given")
    p.add_argument("--hold-ms", type=float, default=18.0, help="Mouse button press duration in ms")
    p.add_argument("--settle-ms", type=float, default=90.0, help="Wait time after action before screenshot")
    p.add_argument("--unstuck", action="store_true", help="Click safe neutral spot first to recover dropped focus")
    p.add_argument("--force", action="store_true", help="Skip overlay ownership check")
    p.add_argument("--dry-run", action="store_true", help="Validate target and capture without clicking")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--profile", help="Path to JSON calibration profile")
    parser.add_argument("--title", default=None, help="Target window title prefix")
    parser.add_argument("--process", default=None, help="Target process name (e.g. crosvm.exe)")
    parser.add_argument("--use-window-rect", action="store_true")
    parser.add_argument("--restore", action="store_true", help="Restore window if minimized")

    sub = parser.add_subparsers(dest="cmd", required=True)

    p_prev = sub.add_parser("preview-ui", help="Render configured UI markers & cost bar box onto live capture")
    p_prev.add_argument("--out", required=True, help="Output PNG path")

    p_step = sub.add_parser("step", help="Atomic unpause -> wait -> re-pause step with cost-bar delta")
    p_step.add_argument("--wait-ms", type=float, default=30.0, help="Delay between unpause and re-pause clicks (ms)")
    _add_common_obs_flags(p_step)

    p_pa = sub.add_parser("pause-action", help="Atomic unpause -> click target -> re-pause batch")
    p_pa.add_argument("--rx", type=float, required=True)
    p_pa.add_argument("--ry", type=float, required=True)
    p_pa.add_argument("--pre-wait-ms", type=float, default=25.0)
    p_pa.add_argument("--post-wait-ms", type=float, default=25.0)
    _add_common_obs_flags(p_pa)

    p_co = sub.add_parser("click-observe", help="Click a named button or relative point and observe")
    p_co.add_argument("--button", help="Button name from profile (e.g. pause_btn, speed_btn, manual_btn)")
    p_co.add_argument("--rx", type=float)
    p_co.add_argument("--ry", type=float)
    _add_common_obs_flags(p_co)

    args = parser.parse_args()
    cfg = resolve_config(args)
    win = find_window(title_prefix=cfg["title"], process_name=cfg["process"], restore=args.restore)

    {
        "preview-ui": cmd_preview_ui,
        "step": cmd_step,
        "pause-action": cmd_pause_action,
        "click-observe": cmd_click_observe,
    }[args.cmd](args, cfg, win)


if __name__ == "__main__":
    main()
