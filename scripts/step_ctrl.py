"""Atomic pseudo-turn-based step controller for Arknights (Win32 & MuMu nemu_ipc).

Bundles low-latency input sequences ("unpause -> short wait -> re-pause") with
before/after cost-bar telemetry and cropped screenshots into a single CLI
invocation so an LLM agent only makes decisions while the game is safely paused.

Usage examples:
  python scripts/step_ctrl.py preview-ui --profile knowledge/profiles/mumu-cn.json --out tmp/ui_preview.png
  python scripts/step_ctrl.py step --profile knowledge/profiles/mumu-cn.json --wait-ms 30 --save-dir tmp/step1
  python scripts/step_ctrl.py pause-action --profile knowledge/profiles/mumu-cn.json --rx 0.52 --ry 0.34 --save-dir tmp/sel
  python scripts/step_ctrl.py click-observe --profile knowledge/profiles/mumu-cn.json --button speed_btn --save-dir tmp/spd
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

from ak_backend import GameBackend, crop_relative, open_backend
from ak_window import load_profile, precise_sleep_ms, save_image
from cost_bar import (
    DEFAULT_BAR_BOX_REL,
    DEFAULT_PX_PER_TICK,
    compute_tick_delta,
    read_cost_bar,
    read_cost_bar_from_frame,
)

# Typical 16:9 battle HUD coordinates (ratios of active game area).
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
        "backend": getattr(args, "backend", None) or prof.get("backend", "win32"),
        "title": getattr(args, "title", None) or prof.get("window_title", "アークナイツ"),
        "process": getattr(args, "process", None) or prof.get("process_name"),
        "use_window_rect": bool(getattr(args, "use_window_rect", False) or prof.get("use_window_rect", False)),
        "mumu_root": getattr(args, "mumu_root", None) or prof.get("mumu_root"),
        "dll_path": prof.get("dll_path"),
        "mumu_index": (
            args.mumu_index if getattr(args, "mumu_index", None) is not None else int(prof.get("mumu_index", 0))
        ),
        "mumu_display_id": int(prof.get("mumu_display_id", 0)),
        "mumu_flip_y": bool(prof.get("mumu_flip_y", True)),
        "mumu_channel_order": prof.get("mumu_channel_order", "RGBA"),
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
    be: GameBackend,
    cfg: dict[str, Any],
    save_dir: Path | None,
    prefix: str,
    crops: list[tuple[str, list[float]]],
    save_full: bool = True,
) -> tuple[dict[str, Any], np.ndarray | None]:
    files: dict[str, str] = {}
    full_arr: np.ndarray | None = None

    if save_dir is not None or crops:
        full_arr = be.capture_full()
        bar = read_cost_bar_from_frame(
            full_arr,
            bar_box_rel=cfg["cost_bar_box_rel"],
            px_per_tick=cfg["px_per_tick"],
            bar_px_at_phase0=cfg["bar_px_at_phase0"],
        )
        if save_dir is not None and save_full:
            files["full"] = str(save_image(full_arr, save_dir / f"{prefix}_full.png"))
        for idx, (name, rel) in enumerate(crops):
            sub = crop_relative(full_arr, rel)
            if save_dir is not None:
                tag = f"{prefix}_{name}" if name != "crop" or len(crops) == 1 else f"{prefix}_crop{idx}"
                files[name if name not in files else f"{name}_{idx}"] = str(save_image(sub, save_dir / f"{tag}.png"))
    else:
        bar = read_cost_bar(
            be,
            bar_box_rel=cfg["cost_bar_box_rel"],
            px_per_tick=cfg["px_per_tick"],
            bar_px_at_phase0=cfg["bar_px_at_phase0"],
        )

    return {"cost_bar": bar, "files": files}, full_arr


def frame_diff_mean(a: np.ndarray | None, b: np.ndarray | None) -> float | None:
    if a is None or b is None or a.shape != b.shape:
        return None
    diff = np.abs(a.astype(np.int16) - b.astype(np.int16)).mean()
    return round(float(diff), 3)


def maybe_unstuck(be: GameBackend, cfg: dict[str, Any], force: bool) -> dict[str, Any]:
    rx, ry = cfg["buttons"]["unstuck_spot"]
    res = be.click_rel(rx, ry, hold_ms=cfg["hold_ms"], force=force)
    precise_sleep_ms(30.0)
    return res


def cmd_preview_ui(args: argparse.Namespace, cfg: dict[str, Any], be: GameBackend) -> None:
    arr = be.capture_full()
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
                "backend": be.describe(),
                "buttons": cfg["buttons"],
                "cost_bar_box_rel": cfg["cost_bar_box_rel"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def cmd_step(args: argparse.Namespace, cfg: dict[str, Any], be: GameBackend) -> None:
    prx, pry = cfg["buttons"]["pause_btn"]
    crops = [parse_named_crop(s) for s in (args.crop or [])]
    save_dir = Path(args.save_dir) if args.save_dir else None

    if args.dry_run:
        ok, hit = be.check_rel_point(prx, pry)
        before, _ = capture_bundle(be, cfg, save_dir, "dryrun", crops, save_full=not args.no_full)
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "backend": be.name,
                    "pause_rel": [prx, pry],
                    "overlay_ok": ok,
                    "overlay_hit": hit,
                    "observation": before,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    before, arr_before = capture_bundle(be, cfg, save_dir, "before", crops, save_full=not args.no_full)
    if args.unstuck:
        maybe_unstuck(be, cfg, force=args.force)

    t0 = time.perf_counter()
    be.click_rel(prx, pry, hold_ms=args.hold_ms, force=args.force)
    precise_sleep_ms(args.wait_ms)
    be.click_rel(prx, pry, hold_ms=args.hold_ms, force=args.force)
    action_ms = (time.perf_counter() - t0) * 1000.0

    precise_sleep_ms(args.settle_ms)
    after, arr_after = capture_bundle(be, cfg, save_dir, "after", crops, save_full=not args.no_full)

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
        "backend": be.name,
        "wait_ms": args.wait_ms,
        "actual_action_ms": round(action_ms, 2),
        "before": before,
        "after": after,
        "delta": delta,
        "frame_diff_mean": frame_diff_mean(arr_before, arr_after),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_pause_action(args: argparse.Namespace, cfg: dict[str, Any], be: GameBackend) -> None:
    """Unpause -> click target coordinate (e.g. deployed operator) -> re-pause in one batch."""
    prx, pry = cfg["buttons"]["pause_btn"]
    crops = [parse_named_crop(s) for s in (args.crop or [])]
    save_dir = Path(args.save_dir) if args.save_dir else None

    if args.dry_run:
        ok_p, hit_p = be.check_rel_point(prx, pry)
        ok_t, hit_t = be.check_rel_point(args.rx, args.ry)
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "backend": be.name,
                    "pause_rel": [prx, pry],
                    "target_rel": [args.rx, args.ry],
                    "pause_overlay_ok": ok_p,
                    "target_overlay_ok": ok_t,
                    "hits": {"pause": hit_p, "target": hit_t},
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    before, arr_before = capture_bundle(be, cfg, save_dir, "before", crops, save_full=not args.no_full)
    if args.unstuck:
        maybe_unstuck(be, cfg, force=args.force)

    t0 = time.perf_counter()
    be.click_rel(prx, pry, hold_ms=args.hold_ms, force=args.force)
    precise_sleep_ms(args.pre_wait_ms)
    be.click_rel(args.rx, args.ry, hold_ms=args.hold_ms, force=args.force)
    precise_sleep_ms(args.post_wait_ms)
    be.click_rel(prx, pry, hold_ms=args.hold_ms, force=args.force)
    action_ms = (time.perf_counter() - t0) * 1000.0

    precise_sleep_ms(args.settle_ms)
    after, arr_after = capture_bundle(be, cfg, save_dir, "after", crops, save_full=not args.no_full)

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
                "backend": be.name,
                "target_rel": [args.rx, args.ry],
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


def cmd_click_observe(args: argparse.Namespace, cfg: dict[str, Any], be: GameBackend) -> None:
    if args.button:
        if args.button not in cfg["buttons"]:
            sys.exit(f"Unknown button {args.button!r}; available: {sorted(cfg['buttons'])}")
        rx, ry = cfg["buttons"][args.button]
    else:
        if args.rx is None or args.ry is None:
            sys.exit("Specify either --button NAME or both --rx and --ry")
        rx, ry = args.rx, args.ry

    crops = [parse_named_crop(s) for s in (args.crop or [])]
    save_dir = Path(args.save_dir) if args.save_dir else None

    if args.dry_run:
        ok, hit = be.check_rel_point(rx, ry)
        print(
            json.dumps(
                {"dry_run": True, "backend": be.name, "target_rel": [rx, ry], "overlay_ok": ok, "hit": hit},
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    if args.unstuck:
        maybe_unstuck(be, cfg, force=args.force)

    click_res = be.click_rel(rx, ry, hold_ms=args.hold_ms, force=args.force)
    precise_sleep_ms(args.settle_ms)
    obs, _ = capture_bundle(be, cfg, save_dir, "after", crops, save_full=not args.no_full)
    print(
        json.dumps(
            {
                "action": "click_observe",
                "backend": be.name,
                "button": args.button,
                "target_rel": [rx, ry],
                "click_result": click_res,
                "after": obs,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def cmd_drag_observe(args: argparse.Namespace, cfg: dict[str, Any], be: GameBackend) -> None:
    crops = [parse_named_crop(s) for s in (args.crop or [])]
    save_dir = Path(args.save_dir) if args.save_dir else None

    if args.dry_run:
        ok0, hit0 = be.check_rel_point(args.x0, args.y0)
        ok1, hit1 = be.check_rel_point(args.x1, args.y1)
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "backend": be.name,
                    "start_rel": [args.x0, args.y0],
                    "end_rel": [args.x1, args.y1],
                    "overlay_ok": ok0 and ok1,
                    "hits": {"start": hit0, "end": hit1},
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    if args.unstuck:
        maybe_unstuck(be, cfg, force=args.force)

    drag_res = be.drag_rel(
        args.x0,
        args.y0,
        args.x1,
        args.y1,
        duration_ms=args.duration_ms,
        steps=args.steps,
        start_hold_ms=args.start_hold_ms,
        end_hold_ms=args.end_hold_ms,
        force=args.force,
    )
    precise_sleep_ms(args.settle_ms)
    obs, _ = capture_bundle(be, cfg, save_dir, "after", crops, save_full=not args.no_full)
    print(
        json.dumps(
            {
                "action": "drag_observe",
                "backend": be.name,
                "start_rel": [args.x0, args.y0],
                "end_rel": [args.x1, args.y1],
                "drag_result": drag_res,
                "after": obs,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def run_batch_ops(
    be: GameBackend,
    cfg: dict[str, Any],
    ops: list[dict[str, Any]],
    save_dir: Path | None = None,
    crops: list[tuple[str, list[float]]] | None = None,
    save_full: bool = True,
    force: bool = False,
    dry_run: bool = False,
) -> list[dict[str, Any]]:
    """Execute a sequence of UI actions (click/drag/sleep/capture/step) in one invocation."""
    results: list[dict[str, Any]] = []
    crops = crops or []

    for idx, spec in enumerate(ops):
        op = str(spec.get("op", "")).lower()
        entry: dict[str, Any] = {"index": idx, "op": op}

        if op == "sleep":
            ms = float(spec.get("ms", 100.0))
            entry["ms"] = ms
            if not dry_run:
                precise_sleep_ms(ms)
            results.append(entry)
            continue

        if op == "click":
            if "button" in spec and spec["button"]:
                btn = str(spec["button"])
                if btn not in cfg["buttons"]:
                    raise ValueError(f"Unknown button {btn!r} in op #{idx}")
                rx, ry = cfg["buttons"][btn]
                entry["button"] = btn
            else:
                rx, ry = float(spec["rx"]), float(spec["ry"])
            hold_ms = float(spec.get("hold_ms", cfg["hold_ms"]))
            entry["target_rel"] = [rx, ry]
            if dry_run:
                ok, hit = be.check_rel_point(rx, ry)
                entry["overlay_ok"] = ok
                entry["hit"] = hit
            else:
                entry["result"] = be.click_rel(rx, ry, hold_ms=hold_ms, force=force)
            results.append(entry)
            continue

        if op == "drag":
            rx0, ry0 = float(spec["x0"]), float(spec["y0"])
            rx1, ry1 = float(spec["x1"]), float(spec["y1"])
            entry["start_rel"] = [rx0, ry0]
            entry["end_rel"] = [rx1, ry1]
            if dry_run:
                ok0, _ = be.check_rel_point(rx0, ry0)
                ok1, _ = be.check_rel_point(rx1, ry1)
                entry["overlay_ok"] = ok0 and ok1
            else:
                entry["result"] = be.drag_rel(
                    rx0,
                    ry0,
                    rx1,
                    ry1,
                    duration_ms=float(spec.get("duration_ms", 320.0)),
                    steps=int(spec.get("steps", 20)),
                    start_hold_ms=float(spec.get("start_hold_ms", 30.0)),
                    end_hold_ms=float(spec.get("end_hold_ms", 40.0)),
                    force=force,
                )
            results.append(entry)
            continue

        if op == "capture":
            name = str(spec.get("name", f"cap_{idx:02d}"))
            entry["name"] = name
            obs, _ = capture_bundle(be, cfg, save_dir, name, crops, save_full=save_full)
            entry["observation"] = obs
            results.append(entry)
            continue

        if op == "step":
            prx, pry = cfg["buttons"]["pause_btn"]
            wait_ms = float(spec.get("wait_ms", 30.0))
            hold_ms = float(spec.get("hold_ms", cfg["hold_ms"]))
            entry["wait_ms"] = wait_ms
            if dry_run:
                ok, hit = be.check_rel_point(prx, pry)
                entry["overlay_ok"] = ok
                entry["hit"] = hit
            else:
                be.click_rel(prx, pry, hold_ms=hold_ms, force=force)
                precise_sleep_ms(wait_ms)
                be.click_rel(prx, pry, hold_ms=hold_ms, force=force)
            results.append(entry)
            continue

        raise ValueError(f"Unsupported batch op {op!r} at index {idx}")

    return results


def cmd_batch(args: argparse.Namespace, cfg: dict[str, Any], be: GameBackend) -> None:
    if args.ops_file:
        ops = json.loads(Path(args.ops_file).read_text(encoding="utf-8"))
    elif args.ops:
        ops = json.loads(args.ops)
    else:
        sys.exit("Specify either --ops-file PATH or --ops JSON_ARRAY")
    if not isinstance(ops, list):
        sys.exit("Batch ops must be a JSON array")

    crops = [parse_named_crop(s) for s in (args.crop or [])]
    save_dir = Path(args.save_dir) if args.save_dir else None
    results = run_batch_ops(
        be=be,
        cfg=cfg,
        ops=ops,
        save_dir=save_dir,
        crops=crops,
        save_full=not args.no_full,
        force=args.force,
        dry_run=args.dry_run,
    )
    print(
        json.dumps(
            {
                "action": "batch",
                "backend": be.name,
                "dry_run": args.dry_run,
                "count": len(results),
                "results": results,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def _add_common_obs_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("--save-dir", help="Directory to save before/after screenshots")
    p.add_argument("--crop", action="append", help="Relative crop [name=]x0,y0,x1,y1 (repeatable)")
    p.add_argument("--no-full", action="store_true", help="Skip saving full screenshots when crops are given")
    p.add_argument("--hold-ms", type=float, default=18.0, help="Press duration in ms")
    p.add_argument("--settle-ms", type=float, default=90.0, help="Wait time after action before screenshot")
    p.add_argument("--unstuck", action="store_true", help="Click neutral spot first to recover dropped focus")
    p.add_argument("--force", action="store_true", help="Skip overlay ownership check (win32)")
    p.add_argument("--dry-run", action="store_true", help="Validate target and capture without clicking")


def _add_backend_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("--profile", default=argparse.SUPPRESS, help="Path to JSON calibration profile")
    p.add_argument("--backend", choices=["win32", "mumu"], default=argparse.SUPPRESS)
    p.add_argument("--title", default=argparse.SUPPRESS, help="Target window title prefix (win32)")
    p.add_argument("--process", default=argparse.SUPPRESS, help="Target process name (win32)")
    p.add_argument("--use-window-rect", action="store_true", default=argparse.SUPPRESS)
    p.add_argument("--mumu-root", default=argparse.SUPPRESS)
    p.add_argument("--mumu-index", type=int, default=argparse.SUPPRESS)
    p.add_argument("--restore", action="store_true", default=argparse.SUPPRESS, help="Restore window if minimized (win32)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    _add_backend_flags(parser)

    sub = parser.add_subparsers(dest="cmd", required=True)

    p_prev = sub.add_parser("preview-ui", help="Render configured UI markers & cost bar box onto live capture")
    _add_backend_flags(p_prev)
    p_prev.add_argument("--out", required=True, help="Output PNG path")

    p_step = sub.add_parser("step", help="Atomic unpause -> wait -> re-pause step with cost-bar delta")
    _add_backend_flags(p_step)
    p_step.add_argument("--wait-ms", type=float, default=30.0, help="Delay between unpause and re-pause clicks (ms)")
    _add_common_obs_flags(p_step)

    p_pa = sub.add_parser("pause-action", help="Atomic unpause -> click target -> re-pause batch")
    _add_backend_flags(p_pa)
    p_pa.add_argument("--rx", type=float, required=True)
    p_pa.add_argument("--ry", type=float, required=True)
    p_pa.add_argument("--pre-wait-ms", type=float, default=25.0)
    p_pa.add_argument("--post-wait-ms", type=float, default=25.0)
    _add_common_obs_flags(p_pa)

    p_co = sub.add_parser("click-observe", help="Click a named button or relative point and observe")
    _add_backend_flags(p_co)
    p_co.add_argument("--button", help="Button name from profile (e.g. pause_btn, speed_btn, manual_btn)")
    p_co.add_argument("--rx", type=float)
    p_co.add_argument("--ry", type=float)
    _add_common_obs_flags(p_co)

    p_do = sub.add_parser("drag-observe", help="Smooth drag between relative coordinates and observe")
    _add_backend_flags(p_do)
    p_do.add_argument("--x0", type=float, required=True)
    p_do.add_argument("--y0", type=float, required=True)
    p_do.add_argument("--x1", type=float, required=True)
    p_do.add_argument("--y1", type=float, required=True)
    p_do.add_argument("--duration-ms", type=float, default=320.0)
    p_do.add_argument("--steps", type=int, default=20)
    p_do.add_argument("--start-hold-ms", type=float, default=30.0)
    p_do.add_argument("--end-hold-ms", type=float, default=40.0)
    _add_common_obs_flags(p_do)

    p_ba = sub.add_parser("batch", help="Execute a JSON sequence of click/drag/sleep/capture/step ops")
    _add_backend_flags(p_ba)
    p_ba.add_argument("--ops-file", help="Path to JSON file containing list of op objects")
    p_ba.add_argument("--ops", help="Inline JSON array of op objects")
    _add_common_obs_flags(p_ba)

    args = parser.parse_args()
    cfg = resolve_config(args)
    with open_backend(cfg, restore=bool(getattr(args, "restore", False))) as be:
        {
            "preview-ui": cmd_preview_ui,
            "step": cmd_step,
            "pause-action": cmd_pause_action,
            "click-observe": cmd_click_observe,
            "drag-observe": cmd_drag_observe,
            "batch": cmd_batch,
        }[args.cmd](args, cfg, be)


if __name__ == "__main__":
    main()
