"""Atomic pseudo-turn-based step controller for Arknights (Win32 & MuMu nemu_ipc).

Bundles low-latency input sequences ("unpause -> short wait -> re-pause") with
before/after cost-bar telemetry, the screen state as numbers (state_detect.py) and
small screenshots into a single CLI invocation, so an LLM agent only makes decisions
while the game is safely paused and looks at images only when the numbers are not enough.

Usage examples:
  python scripts/step_ctrl.py preview-ui --profile knowledge/profiles/mumu-cn.json --out tmp/ui_preview.png
  python scripts/step_ctrl.py step --profile knowledge/profiles/mumu-cn.json --wait-ms 30 --save-dir tmp/step1
  python scripts/step_ctrl.py pause-action --profile knowledge/profiles/mumu-cn.json --rx 0.52 --ry 0.34 --save-dir tmp/sel
  python scripts/step_ctrl.py click-observe --profile knowledge/profiles/mumu-cn.json --button speed_btn --save-dir tmp/spd
  python scripts/step_ctrl.py wait-until --profile knowledge/profiles/mumu-cn.json --until "cost>=12" --timeout-ms 20000
  python scripts/step_ctrl.py wait-until --profile knowledge/profiles/mumu-cn.json --until "ticks>=90" \
      --crop lane=0.05,0.2,0.4,0.5 --until region_changed=lane --sheet lane --sheet-every 15 --save-dir tmp/w1

Observation policy (issue #3): the JSON always carries the numbers ("state"); images are saved
only when needed:
  - the full screen only with --full, or (default "auto") when the scene changed or is not a battle
  - crops (--crop; in battle without --crop, the profile's "default_crops") are saved after the
    action, not before (--save-before to keep both)
  - nothing is saved when the frame did not change (mean pixel diff < --diff-threshold)
  - large images are scaled by --scale (profile "obs_scale", default 0.5)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import numpy as np
from PIL import Image, ImageDraw

from ak_backend import GameBackend, crop_relative, open_backend
from ak_window import load_profile, precise_sleep_ms
from cost_bar import (
    DEFAULT_BAR_BOX_REL,
    DEFAULT_BAR_THRESHOLD,
    DEFAULT_PX_PER_TICK,
    compute_tick_delta,
    read_cost_bar_from_frame,
)
from state_detect import detect_state

# Typical 16:9 battle HUD coordinates (ratios of active game area).
# Always verify with `preview-ui` and override in your environment profile.
DEFAULT_BUTTONS: dict[str, list[float]] = {
    "pause_btn": [0.945, 0.065],
    "speed_btn": [0.875, 0.065],
    "manual_btn": [0.805, 0.065],
    "unstuck_spot": [0.500, 0.025],
}

DEFAULT_OBS_SCALE = 0.5
DEFAULT_DIFF_THRESHOLD = 0.8  # mean |Δ| over 0-255; below this the frame "did not change"
MIN_SCALED_WIDTH = 240  # crops narrower than this after scaling are saved at full size


def resolve_config(args: argparse.Namespace) -> dict[str, Any]:
    prof = load_profile(args.profile) if getattr(args, "profile", None) else {}
    buttons = dict(DEFAULT_BUTTONS)
    buttons.update(prof.get("buttons", {}))
    return {
        "profile": prof,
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
        "cost_bar_threshold": int(prof.get("cost_bar_threshold", DEFAULT_BAR_THRESHOLD)),
        "px_per_tick": float(prof.get("px_per_tick", DEFAULT_PX_PER_TICK)),
        "bar_px_at_phase0": float(prof.get("bar_px_at_phase0", 0.0)),
        "buttons": buttons,
        "hold_ms": float(prof.get("click_hold_ms", 18.0)),
        "default_crops": prof.get("default_crops", {}),
        "obs_scale": float(prof.get("obs_scale", DEFAULT_OBS_SCALE)),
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


def crops_from_args(args: argparse.Namespace, cfg: dict[str, Any]) -> list[tuple[str, list[float]]]:
    """Explicit --crop specs. (The profile's default_crops are added per frame, in battle only.)"""
    return [parse_named_crop(s) for s in (getattr(args, "crop", None) or [])]


def default_crops(cfg: dict[str, Any]) -> list[tuple[str, list[float]]]:
    return [(k, [float(v) for v in box]) for k, box in (cfg.get("default_crops") or {}).items() if not k.startswith("_")]


# ----------------------------------------------------------------------------- observation


@dataclass
class ObsOptions:
    """How much to save for one observation (issue #3)."""

    save_dir: Path | None = None
    full: bool | str = "auto"  # True / False / "auto"
    scale: float = DEFAULT_OBS_SCALE
    diff_threshold: float | None = DEFAULT_DIFF_THRESHOLD  # None: always save
    with_state: bool = True


def obs_options_from_args(args: argparse.Namespace, cfg: dict[str, Any]) -> ObsOptions:
    full: bool | str = "auto"
    if getattr(args, "full", False):
        full = True
    elif getattr(args, "no_full", False):
        full = False
    scale = getattr(args, "scale", None)
    diff = getattr(args, "diff_threshold", None)
    return ObsOptions(
        save_dir=Path(args.save_dir) if getattr(args, "save_dir", None) else None,
        full=full,
        scale=float(scale) if scale is not None else cfg.get("obs_scale", DEFAULT_OBS_SCALE),
        diff_threshold=None if getattr(args, "always_save", False) else (DEFAULT_DIFF_THRESHOLD if diff is None else diff),
    )


def save_scaled(arr: np.ndarray, path: Path, scale: float) -> dict[str, Any]:
    img = Image.fromarray(arr.astype(np.uint8))
    if scale < 1.0 and img.width * scale >= MIN_SCALED_WIDTH:
        img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.LANCZOS)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return {"path": str(path), "size": [img.width, img.height]}


def read_bar(arr: np.ndarray, cfg: dict[str, Any]) -> dict[str, Any] | None:
    return read_cost_bar_from_frame(
        arr,
        bar_box_rel=cfg["cost_bar_box_rel"],
        px_per_tick=cfg["px_per_tick"],
        bar_px_at_phase0=cfg["bar_px_at_phase0"],
        threshold=cfg.get("cost_bar_threshold", DEFAULT_BAR_THRESHOLD),
    )


def frame_diff_mean(a: np.ndarray | None, b: np.ndarray | None) -> float | None:
    if a is None or b is None or a.shape != b.shape:
        return None
    # Subsample: the mean over every 4th pixel is plenty to tell "nothing happened".
    diff = np.abs(a[::4, ::4].astype(np.int16) - b[::4, ::4].astype(np.int16)).mean()
    return round(float(diff), 3)


def capture_bundle(
    be: GameBackend,
    cfg: dict[str, Any],
    opts: ObsOptions,
    prefix: str,
    crops: list[tuple[str, list[float]]],
    prev_arr: np.ndarray | None = None,
    prev_state: dict[str, Any] | None = None,
    save_images: bool = True,
) -> tuple[dict[str, Any], np.ndarray]:
    """Capture once; return numbers always, image paths only when worth looking at."""
    arr = be.capture_full()
    bar = read_bar(arr, cfg)
    obs: dict[str, Any] = {"cost_bar": bar}
    if opts.with_state:
        obs["state"] = detect_state(arr, cfg.get("profile"), cost_bar=bar)
    files: dict[str, Any] = {}

    changed: bool | None = None
    if prev_arr is not None:
        diff = frame_diff_mean(prev_arr, arr)
        obs["frame_diff_mean"] = diff
        if diff is not None and opts.diff_threshold is not None:
            changed = diff >= opts.diff_threshold
            obs["changed"] = changed

    if opts.save_dir is not None and save_images and changed is not False:
        scene = (obs.get("state") or {}).get("scene")
        scene_changed = prev_state is not None and prev_state.get("scene") != scene
        if opts.full is True:
            want_full = True
        elif opts.full is False:
            want_full = False
        else:  # auto: numbers describe battles; show the screen for menus or when the scene flipped
            want_full = scene_changed or scene == "other" or not opts.with_state
        if want_full:
            files["full"] = save_scaled(arr, opts.save_dir / f"{prefix}_full.png", opts.scale)
        elif not crops and scene in ("battle_running", "battle_paused"):
            crops = default_crops(cfg)
        for idx, (name, rel) in enumerate(crops):
            key = name if name not in files else f"{name}_{idx}"
            files[key] = save_scaled(crop_relative(arr, rel), opts.save_dir / f"{prefix}_{key}.png", opts.scale)
    obs["files"] = files
    return obs, arr


def tick_delta(before: dict[str, Any], after: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any] | None:
    if before.get("cost_bar") and after.get("cost_bar"):
        return compute_tick_delta(
            before["cost_bar"]["width"],
            after["cost_bar"]["width"],
            px_per_tick=cfg["px_per_tick"],
            bar_px_at_phase0=cfg["bar_px_at_phase0"],
        )
    return None


def maybe_unstuck(be: GameBackend, cfg: dict[str, Any], force: bool) -> dict[str, Any]:
    rx, ry = cfg["buttons"]["unstuck_spot"]
    res = be.click_rel(rx, ry, hold_ms=cfg["hold_ms"], force=force)
    precise_sleep_ms(30.0)
    return res


def dump(obj: Any) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


# ----------------------------------------------------------------------------- wait-until (issue #2)

COND_RE = re.compile(r"^\s*(cost|ticks|killed|enemies|life|deploy_left|ready_cards)\s*(>=|<=|==|!=|>|<)\s*(-?\d+(?:\.\d+)?)\s*$")
REGION_RE = re.compile(r"^\s*region_changed\s*=\s*([\w-]+)\s*(?::\s*(\d+(?:\.\d+)?))?\s*$")
SCENE_RE = re.compile(r"^\s*scene\s*(==|!=)\s*(\w+)\s*$")
OPS: dict[str, Callable[[float, float], bool]] = {
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    ">": lambda a, b: a > b,
    "<": lambda a, b: a < b,
}
FIELD_OF = {"cost": "cost", "killed": "enemies", "enemies": "enemies", "life": "life", "deploy_left": "deploy_left", "ready_cards": "cards"}
DEFAULT_REGION_THRESHOLD = 12.0


@dataclass
class Condition:
    text: str
    kind: str  # "num" | "region" | "scene"
    key: str = ""
    op: str = ">="
    value: float = 0.0
    svalue: str = ""
    threshold: float = DEFAULT_REGION_THRESHOLD

    def check(self, values: dict[str, Any]) -> bool:
        if self.kind == "region":
            d = values.get("region_diff", {}).get(self.key)
            return d is not None and d >= self.threshold
        v = values.get(self.key)
        if v is None:
            return False
        if self.kind == "scene":
            return (v == self.svalue) if self.op == "==" else (v != self.svalue)
        return OPS[self.op](float(v), self.value)


def parse_condition(text: str) -> Condition:
    m = COND_RE.match(text)
    if m:
        key = "killed" if m.group(1) == "enemies" else m.group(1)
        return Condition(text=text.strip(), kind="num", key=key, op=m.group(2), value=float(m.group(3)))
    m = REGION_RE.match(text)
    if m:
        thr = float(m.group(2)) if m.group(2) else DEFAULT_REGION_THRESHOLD
        return Condition(text=text.strip(), kind="region", key=m.group(1), threshold=thr)
    m = SCENE_RE.match(text)
    if m:
        return Condition(text=text.strip(), kind="scene", key="scene", op=m.group(1), svalue=m.group(2))
    raise ValueError(
        f"Bad condition {text!r}. Use cost>=N, ticks>=T, killed>=N, life<N, deploy_left<=N, "
        "ready_cards>=N, region_changed=<crop name>[:threshold], scene!=battle_running"
    )


class TickCounter:
    """Accumulate game ticks from successive cost-bar widths (1 cost = 30 ticks, wraps at 30)."""

    def __init__(self, px_per_tick: float, phase0: float = 0.0) -> None:
        self.px_per_tick = px_per_tick
        self.phase0 = phase0
        self.last: int | None = None
        self.ticks = 0.0
        self.gaps = 0  # polls without a readable bar (cost 99, overlay, ...)

    def update(self, width: int | None) -> float:
        if width is None:
            self.gaps += 1
            return self.ticks
        if self.last is not None:
            d = compute_tick_delta(self.last, width, self.px_per_tick, self.phase0)["delta_ticks_est"]
            if d > 0:  # small negative values are detection jitter
                self.ticks += d
        self.last = width
        return self.ticks


def default_reader(cfg: dict[str, Any], fields: set[str]) -> Callable[[np.ndarray], dict[str, Any]]:
    def read(arr: np.ndarray) -> dict[str, Any]:
        bar = read_bar(arr, cfg)
        st = detect_state(arr, cfg.get("profile"), fields=fields)
        st["bar_width"] = bar["width"] if bar else None
        return st

    return read


def compose_sheet(frames: list[np.ndarray], labels: list[str], cols: int = 4, width: int = 240) -> Image.Image:
    tiles = []
    for fr, lab in zip(frames, labels):
        im = Image.fromarray(fr.astype(np.uint8))
        h = max(1, round(im.height * width / im.width))
        im = im.resize((width, h), Image.LANCZOS)
        ImageDraw.Draw(im).text((3, 2), lab, fill=(255, 0, 255))
        tiles.append(im)
    th = max(t.height for t in tiles)
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * width, rows * th), (0, 0, 0))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * width, (i // cols) * th))
    return sheet


def run_wait_until(
    be: GameBackend,
    cfg: dict[str, Any],
    conditions: list[Condition],
    timeout_ms: float = 30000.0,
    poll_ms: float = 0.0,
    crops: list[tuple[str, list[float]]] | None = None,
    opts: ObsOptions | None = None,
    sheet_crop: str | None = None,
    sheet_every_ticks: float = 15.0,
    sheet_max: int = 12,
    sheet_cols: int = 4,
    sheet_width: int = 240,
    reader: Callable[[np.ndarray], dict[str, Any]] | None = None,
    clock: Callable[[], float] = time.perf_counter,
    settle_ms: float = 90.0,
    force: bool = False,
    leave_scene_polls: int = 3,
) -> dict[str, Any]:
    """Resume the paused game, poll until a condition holds, pause again, return numbers.

    Conditions are OR-ed. Always stops on timeout, or when the battle HUD disappears
    (stage cleared/failed, a dialog) for `leave_scene_polls` polls in a row.
    """
    crops = crops or []
    opts = opts or ObsOptions()
    crop_map = dict(crops)
    fields = {FIELD_OF[c.key] for c in conditions if c.kind == "num" and c.key in FIELD_OF}
    if reader is None:
        reader = default_reader(cfg, fields)
    for c in conditions:
        if c.kind == "region" and c.key not in crop_map:
            raise ValueError(f"region_changed={c.key}: no crop named {c.key!r} (add --crop {c.key}=x0,y0,x1,y1)")
    if sheet_crop and sheet_crop not in crop_map:
        raise ValueError(f"--sheet {sheet_crop}: no crop with that name")

    prx, pry = cfg["buttons"]["pause_btn"]
    arr0 = be.capture_full()
    s0 = reader(arr0)
    if s0.get("scene") != "battle_paused":
        return {"action": "wait_until", "stopped_by": None, "error": f"game must be paused in battle (scene={s0.get('scene')})", "start": s0}

    region_base = {name: crop_relative(arr0, rel).astype(np.int16) for name, rel in crops}
    counter = TickCounter(cfg["px_per_tick"], cfg["bar_px_at_phase0"])
    counter.update(s0.get("bar_width"))
    last: dict[str, Any] = {"cost": s0.get("cost")}
    sheet_frames: list[np.ndarray] = []
    sheet_labels: list[str] = []
    next_sheet = 0.0

    be.click_rel(prx, pry, hold_ms=cfg["hold_ms"], force=force)
    t0 = clock()
    polls = 0
    away = 0
    stopped_by: str | None = None
    at_stop: dict[str, Any] = {}
    in_battle = True
    seen_running = False
    while True:
        arr = be.capture_full()
        st = reader(arr)
        polls += 1
        ticks = counter.update(st.get("bar_width"))
        scene = st.get("scene")
        values: dict[str, Any] = {"ticks": round(ticks, 1), "scene": scene}
        if scene in ("battle_running", "battle_paused"):
            away = 0
            for k in ("cost", "life", "deploy_left"):
                if st.get(k) is not None:
                    last[k] = st[k]
            if st.get("enemies"):
                last["killed"] = st["enemies"][0]
                last["enemies_total"] = st["enemies"][1]
            if st.get("cards") is not None:
                ready = [c["ready"] for c in st["cards"] if c.get("ready") is not None]
                last["ready_cards"] = sum(ready) if ready else None
        else:
            away += 1
        values.update(last)
        if crops:
            values["region_diff"] = {
                name: round(float(np.abs(crop_relative(arr, crop_map[name]).astype(np.int16) - base).mean()), 2)
                for name, base in region_base.items()
                if any(c.kind == "region" and c.key == name for c in conditions)
            }
        if sheet_crop and ticks >= next_sheet:
            sheet_frames.append(crop_relative(arr, crop_map[sheet_crop]).copy())
            sheet_labels.append(f"+{ticks:.0f}t")
            next_sheet = ticks + sheet_every_ticks

        seen_running = seen_running or scene == "battle_running"
        # Right after the resume click the button can still read "paused": judge scene conditions
        # only once the game has been seen running.
        hit = next((c for c in conditions if (c.kind != "scene" or seen_running) and c.check(values)), None)
        elapsed = (clock() - t0) * 1000.0
        if hit is not None:
            stopped_by, at_stop = hit.text, values
            break
        if away >= leave_scene_polls:
            stopped_by, at_stop, in_battle = f"scene:{scene}", values, False
            break
        if elapsed >= timeout_ms:
            stopped_by, at_stop = "timeout", values
            break
        if poll_ms > 0:
            precise_sleep_ms(poll_ms)

    if in_battle:
        be.click_rel(prx, pry, hold_ms=cfg["hold_ms"], force=force)
        precise_sleep_ms(settle_ms)
    elapsed_ms = (clock() - t0) * 1000.0
    final, arr_f = capture_bundle(be, cfg, opts, "wait", crops, prev_arr=None, prev_state=s0)
    final_ticks = counter.update((final.get("cost_bar") or {}).get("width"))

    out: dict[str, Any] = {
        "action": "wait_until",
        "stopped_by": stopped_by,
        "ticks_elapsed": round(final_ticks, 1),
        "ticks_at_stop": at_stop.get("ticks"),
        "overshoot_ticks": round(final_ticks - float(at_stop.get("ticks") or 0.0), 1),
        "elapsed_ms": round(elapsed_ms, 1),
        "polls": polls,
        "bar_gaps": counter.gaps,
        "at_stop": {k: v for k, v in at_stop.items() if k != "ticks"},
        "after": final,
    }
    if sheet_frames and opts.save_dir is not None:
        if len(sheet_frames) > sheet_max:  # keep an even spread, always the last one
            idx = np.linspace(0, len(sheet_frames) - 1, sheet_max).round().astype(int)
            sheet_frames = [sheet_frames[i] for i in idx]
            sheet_labels = [sheet_labels[i] for i in idx]
        sheet = compose_sheet(sheet_frames, sheet_labels, cols=sheet_cols, width=sheet_width)
        p = opts.save_dir / f"wait_sheet_{sheet_crop}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(p)
        out["sheet"] = {"path": str(p), "size": [sheet.width, sheet.height], "frames": len(sheet_frames)}
    return out


# ----------------------------------------------------------------------------- commands


def cmd_preview_ui(args: argparse.Namespace, cfg: dict[str, Any], be: GameBackend) -> None:
    arr = be.capture_full()
    img = Image.fromarray(arr.astype(np.uint8))
    draw = ImageDraw.Draw(img)
    w, h = img.size

    bx0, by0, bx1, by1 = cfg["cost_bar_box_rel"]
    draw.rectangle([int(w * bx0), int(h * by0), int(w * bx1), int(h * by1)], outline=(255, 220, 0), width=3)
    draw.text((int(w * bx0) + 4, max(0, int(h * by0) - 18)), "cost_bar_box", fill=(255, 220, 0))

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
    dump({"saved": str(out_path), "backend": be.describe(), "buttons": cfg["buttons"], "cost_bar_box_rel": cfg["cost_bar_box_rel"]})


def _before_after(
    args: argparse.Namespace,
    cfg: dict[str, Any],
    be: GameBackend,
    action: Callable[[], None],
) -> dict[str, Any]:
    crops = crops_from_args(args, cfg)
    opts = obs_options_from_args(args, cfg)
    before, arr_before = capture_bundle(be, cfg, opts, "before", crops, save_images=args.save_before)
    if args.unstuck:
        maybe_unstuck(be, cfg, force=args.force)
    t0 = time.perf_counter()
    action()
    action_ms = (time.perf_counter() - t0) * 1000.0
    precise_sleep_ms(args.settle_ms)
    after, _ = capture_bundle(be, cfg, opts, "after", crops, prev_arr=arr_before, prev_state=before.get("state"))
    return {"actual_action_ms": round(action_ms, 2), "before": before, "after": after, "delta": tick_delta(before, after, cfg)}


def cmd_step(args: argparse.Namespace, cfg: dict[str, Any], be: GameBackend) -> None:
    prx, pry = cfg["buttons"]["pause_btn"]
    if args.dry_run:
        ok, hit = be.check_rel_point(prx, pry)
        before, _ = capture_bundle(be, cfg, obs_options_from_args(args, cfg), "dryrun", crops_from_args(args, cfg))
        dump({"dry_run": True, "backend": be.name, "pause_rel": [prx, pry], "overlay_ok": ok, "overlay_hit": hit, "observation": before})
        return

    def act() -> None:
        be.click_rel(prx, pry, hold_ms=args.hold_ms, force=args.force)
        precise_sleep_ms(args.wait_ms)
        be.click_rel(prx, pry, hold_ms=args.hold_ms, force=args.force)

    res = _before_after(args, cfg, be, act)
    dump({"action": "step", "backend": be.name, "wait_ms": args.wait_ms, **res})


def cmd_pause_action(args: argparse.Namespace, cfg: dict[str, Any], be: GameBackend) -> None:
    """Unpause -> click target coordinate (e.g. deployed operator) -> re-pause in one batch."""
    prx, pry = cfg["buttons"]["pause_btn"]
    if args.dry_run:
        ok_p, hit_p = be.check_rel_point(prx, pry)
        ok_t, hit_t = be.check_rel_point(args.rx, args.ry)
        dump(
            {
                "dry_run": True,
                "backend": be.name,
                "pause_rel": [prx, pry],
                "target_rel": [args.rx, args.ry],
                "pause_overlay_ok": ok_p,
                "target_overlay_ok": ok_t,
                "hits": {"pause": hit_p, "target": hit_t},
            }
        )
        return

    def act() -> None:
        be.click_rel(prx, pry, hold_ms=args.hold_ms, force=args.force)
        precise_sleep_ms(args.pre_wait_ms)
        be.click_rel(args.rx, args.ry, hold_ms=args.hold_ms, force=args.force)
        precise_sleep_ms(args.post_wait_ms)
        be.click_rel(prx, pry, hold_ms=args.hold_ms, force=args.force)

    res = _before_after(args, cfg, be, act)
    dump({"action": "pause_action", "backend": be.name, "target_rel": [args.rx, args.ry], **res})


def cmd_click_observe(args: argparse.Namespace, cfg: dict[str, Any], be: GameBackend) -> None:
    if args.button:
        if args.button not in cfg["buttons"]:
            sys.exit(f"Unknown button {args.button!r}; available: {sorted(cfg['buttons'])}")
        rx, ry = cfg["buttons"][args.button]
    else:
        if args.rx is None or args.ry is None:
            sys.exit("Specify either --button NAME or both --rx and --ry")
        rx, ry = args.rx, args.ry

    if args.dry_run:
        ok, hit = be.check_rel_point(rx, ry)
        dump({"dry_run": True, "backend": be.name, "target_rel": [rx, ry], "overlay_ok": ok, "hit": hit})
        return

    holder: dict[str, Any] = {}

    def act() -> None:
        holder["click_result"] = be.click_rel(rx, ry, hold_ms=args.hold_ms, force=args.force)

    res = _before_after(args, cfg, be, act)
    dump({"action": "click_observe", "backend": be.name, "button": args.button, "target_rel": [rx, ry], **holder, **res})


def cmd_drag_observe(args: argparse.Namespace, cfg: dict[str, Any], be: GameBackend) -> None:
    if args.dry_run:
        ok0, hit0 = be.check_rel_point(args.x0, args.y0)
        ok1, hit1 = be.check_rel_point(args.x1, args.y1)
        dump(
            {
                "dry_run": True,
                "backend": be.name,
                "start_rel": [args.x0, args.y0],
                "end_rel": [args.x1, args.y1],
                "overlay_ok": ok0 and ok1,
                "hits": {"start": hit0, "end": hit1},
            }
        )
        return

    holder: dict[str, Any] = {}

    def act() -> None:
        holder["drag_result"] = be.drag_rel(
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

    res = _before_after(args, cfg, be, act)
    dump({"action": "drag_observe", "backend": be.name, "start_rel": [args.x0, args.y0], "end_rel": [args.x1, args.y1], **holder, **res})


def cmd_wait_until(args: argparse.Namespace, cfg: dict[str, Any], be: GameBackend) -> None:
    conds = [parse_condition(c) for c in args.until]
    res = run_wait_until(
        be,
        cfg,
        conds,
        timeout_ms=args.timeout_ms,
        poll_ms=args.poll_ms,
        crops=crops_from_args(args, cfg),
        opts=obs_options_from_args(args, cfg),
        sheet_crop=args.sheet,
        sheet_every_ticks=args.sheet_every,
        sheet_max=args.sheet_max,
        sheet_cols=args.sheet_cols,
        sheet_width=args.sheet_width,
        settle_ms=args.settle_ms,
        force=args.force,
    )
    dump(res)


def run_batch_ops(
    be: GameBackend,
    cfg: dict[str, Any],
    ops: list[dict[str, Any]],
    save_dir: Path | None = None,
    crops: list[tuple[str, list[float]]] | None = None,
    save_full: bool | str = "auto",
    force: bool = False,
    dry_run: bool = False,
    opts: ObsOptions | None = None,
) -> list[dict[str, Any]]:
    """Execute a sequence of UI actions (click/drag/sleep/capture/step/wait_until) in one invocation."""
    results: list[dict[str, Any]] = []
    crops = crops or []
    if opts is None:
        opts = ObsOptions(save_dir=save_dir, full=save_full, scale=cfg.get("obs_scale", DEFAULT_OBS_SCALE))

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
            obs, _ = capture_bundle(be, cfg, opts, name, crops)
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

        if op == "wait_until":
            until = spec.get("until")
            conds = [parse_condition(c) for c in ([until] if isinstance(until, str) else until or [])]
            if not conds:
                raise ValueError(f"wait_until op #{idx} needs 'until'")
            entry["until"] = [c.text for c in conds]
            if not dry_run:
                res = run_wait_until(
                    be,
                    cfg,
                    conds,
                    timeout_ms=float(spec.get("timeout_ms", 30000.0)),
                    poll_ms=float(spec.get("poll_ms", 0.0)),
                    crops=crops,
                    opts=opts,
                    force=force,
                )
                entry["result"] = res
                results.append(entry)
                # Stop the batch when the wait did not end on one of its own conditions.
                if res.get("stopped_by") not in entry["until"] and not spec.get("continue_on_timeout"):
                    entry["batch_stopped"] = True
                    break
                continue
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

    results = run_batch_ops(
        be=be,
        cfg=cfg,
        ops=ops,
        crops=crops_from_args(args, cfg),
        force=args.force,
        dry_run=args.dry_run,
        opts=obs_options_from_args(args, cfg),
    )
    dump({"action": "batch", "backend": be.name, "dry_run": args.dry_run, "count": len(results), "results": results})


def _add_obs_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("--save-dir", help="Directory for screenshots (none are saved without it)")
    p.add_argument("--crop", action="append", help="Relative crop [name=]x0,y0,x1,y1 (repeatable; default: profile default_crops)")
    p.add_argument("--full", action="store_true", help="Always save the full screen")
    p.add_argument("--no-full", action="store_true", help="Never save the full screen (default: auto)")
    p.add_argument("--scale", type=float, help="Scale for saved images (default: profile obs_scale or 0.5)")
    p.add_argument("--diff-threshold", type=float, help=f"Skip images when mean pixel diff < this (default {DEFAULT_DIFF_THRESHOLD})")
    p.add_argument("--always-save", action="store_true", help="Save images even when nothing changed")
    p.add_argument("--settle-ms", type=float, default=90.0, help="Wait time after action before screenshot")
    p.add_argument("--force", action="store_true", help="Skip overlay ownership check (win32)")


def _add_common_obs_flags(p: argparse.ArgumentParser) -> None:
    _add_obs_flags(p)
    p.add_argument("--save-before", action="store_true", help="Also save images of the state before the action")
    p.add_argument("--hold-ms", type=float, default=18.0, help="Press duration in ms")
    p.add_argument("--unstuck", action="store_true", help="Click neutral spot first to recover dropped focus")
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

    p_wu = sub.add_parser("wait-until", help="Resume, auto-pause when a condition holds, return the state as JSON")
    _add_backend_flags(p_wu)
    p_wu.add_argument(
        "--until",
        action="append",
        required=True,
        help="Condition (repeatable, OR): cost>=N, ticks>=T, killed>=N, life<N, deploy_left<=N, "
        "ready_cards>=N, region_changed=<crop>[:thr], scene!=battle_running",
    )
    p_wu.add_argument("--timeout-ms", type=float, default=30000.0, help="Safety stop (default 30 s)")
    p_wu.add_argument("--poll-ms", type=float, default=0.0, help="Sleep between polls (default: poll as fast as capture)")
    p_wu.add_argument("--sheet", help="Crop name to collect into one contact sheet while waiting")
    p_wu.add_argument("--sheet-every", type=float, default=15.0, help="Ticks between sheet frames (default 15)")
    p_wu.add_argument("--sheet-max", type=int, default=12, help="Max frames in the sheet (evenly thinned)")
    p_wu.add_argument("--sheet-cols", type=int, default=4)
    p_wu.add_argument("--sheet-width", type=int, default=240, help="Width of each sheet frame in px")
    _add_obs_flags(p_wu)

    p_ba = sub.add_parser("batch", help="Execute a JSON sequence of click/drag/sleep/capture/step/wait_until ops")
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
            "wait-until": cmd_wait_until,
            "batch": cmd_batch,
        }[args.cmd](args, cfg, be)


if __name__ == "__main__":
    main()
