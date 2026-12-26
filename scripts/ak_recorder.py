"""Self-contained background screen recorder for Arknights (MuMu nemu_ipc & Win32).

Replaces manual OBS recording for AI-driven FK counting, reflexion loops, and
operator mechanic experiments:
- Captures directly via ak_backend (e.g. MuMu nemu_ipc at ~8-9ms/frame)
- Uses a separate writer thread so encoding does not stall capture
- Supports fixed-duration recording (--duration SEC) or stop-file control
  (--stop-file PATH + `stop` subcommand) so AI agents can start/stop cleanly
- Optionally logs per-frame cost bar width while recording (--track-cost-bar)

Usage examples:
  python scripts/ak_recorder.py record --profile knowledge/profiles/mumu-cn.json --out tmp/clip.mp4 --duration 5
  python scripts/ak_recorder.py record --profile knowledge/profiles/mumu-cn.json --out tmp/run.mp4 --stop-file tmp/rec.stop
  python scripts/ak_recorder.py stop --stop-file tmp/rec.stop
"""

from __future__ import annotations

import argparse
import csv
import json
import queue
import signal
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable

import cv2
import numpy as np

from ak_backend import crop_relative, open_backend
from ak_window import load_profile
from cost_bar import DEFAULT_BAR_BOX_REL, DEFAULT_BAR_THRESHOLD, measure_cost_bar_array


def record_loop(
    capture_fn: Callable[[], np.ndarray],
    out_path: str | Path,
    fps: float = 60.0,
    duration_sec: float | None = None,
    stop_file: str | Path | None = None,
    max_duration_sec: float = 600.0,
    scale: float = 1.0,
    track_cost_bar: bool = False,
    bar_box_rel: list[float] = DEFAULT_BAR_BOX_REL,
    queue_size: int = 120,
    bar_threshold: int = DEFAULT_BAR_THRESHOLD,
    cancel: threading.Event | None = None,
    on_started: Callable[[float], None] | None = None,
) -> dict[str, Any]:
    """Record frames from capture_fn into an MP4 file using a dedicated writer thread."""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    stop_path = Path(stop_file) if stop_file else None
    if stop_path and stop_path.exists():
        stop_path.unlink()

    # Probe first frame to initialize dimensions & writer
    first_rgb = capture_fn()
    t_start = time.perf_counter()
    h0, w0 = first_rgb.shape[:2]
    out_w = max(2, int(round(w0 * scale)) & ~1)
    out_h = max(2, int(round(h0 * scale)) & ~1)

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out), fourcc, float(fps), (out_w, out_h))
    if not writer.isOpened():
        raise RuntimeError(f"Failed to open VideoWriter for {out} ({out_w}x{out_h} @ {fps}fps)")

    stop_event = threading.Event()
    frame_q: queue.Queue[tuple[int, float, np.ndarray] | None] = queue.Queue(maxsize=max(8, queue_size))

    stats: dict[str, Any] = {
        "captured": 0,
        "written": 0,
        "dropped": 0,
        "writer_error": None,
    }
    meta_rows: list[list[Any]] = []

    def _writer_worker() -> None:
        try:
            while True:
                item = frame_q.get()
                if item is None:
                    frame_q.task_done()
                    break
                idx, ts, rgb = item
                bar_w = -1
                if track_cost_bar:
                    m = measure_cost_bar_array(crop_relative(rgb, bar_box_rel), threshold=bar_threshold)
                    if m:
                        bar_w = m["width"]
                bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
                if out_w != w0 or out_h != h0:
                    bgr = cv2.resize(bgr, (out_w, out_h), interpolation=cv2.INTER_AREA)
                writer.write(bgr)
                stats["written"] += 1
                meta_rows.append([idx, round(ts, 4), bar_w])
                frame_q.task_done()
        except Exception as exc:
            stats["writer_error"] = repr(exc)
            stop_event.set()

    prev_sigint = None
    prev_sigterm = None
    if threading.current_thread() is threading.main_thread():
        def _handle_sig(_signum: int, _frame: Any) -> None:
            stop_event.set()

        prev_sigint = signal.signal(signal.SIGINT, _handle_sig)
        if hasattr(signal, "SIGTERM"):
            prev_sigterm = signal.signal(signal.SIGTERM, _handle_sig)

    worker = threading.Thread(target=_writer_worker, daemon=True)
    worker.start()

    period = 1.0 / max(1.0, float(fps))
    frame_idx = 0

    try:
        # Enqueue probed first frame
        frame_q.put_nowait((0, 0.0, first_rgb))
        stats["captured"] = 1
        frame_idx = 1
        if on_started is not None:
            on_started(t_start)

        while not stop_event.is_set() and not (cancel and cancel.is_set()):
            now = time.perf_counter()
            elapsed = now - t_start
            if duration_sec is not None and elapsed >= duration_sec:
                break
            if elapsed >= max_duration_sec:
                break
            if stop_path and stop_path.exists():
                break

            # Pace to target FPS
            next_due = t_start + frame_idx * period
            sleep_s = next_due - time.perf_counter()
            if sleep_s > 0.002:
                time.sleep(sleep_s - 0.001)

            rgb = capture_fn()
            ts = time.perf_counter() - t_start
            try:
                frame_q.put_nowait((frame_idx, ts, rgb))
                stats["captured"] += 1
                frame_idx += 1
            except queue.Full:
                stats["dropped"] += 1
    finally:
        # A failed writer may leave a full queue. Never block forever trying to
        # send it a sentinel, or release the writer while it is still in use.
        while worker.is_alive():
            try:
                frame_q.put(None, timeout=0.1)
                break
            except queue.Full:
                continue
        worker.join()
        writer.release()
        if prev_sigint is not None:
            signal.signal(signal.SIGINT, prev_sigint)
        if prev_sigterm is not None and hasattr(signal, "SIGTERM"):
            signal.signal(signal.SIGTERM, prev_sigterm)

    total_sec = max(0.001, time.perf_counter() - t_start)

    meta_csv = out.with_suffix(".frames.csv")
    with meta_csv.open("w", newline="", encoding="utf-8") as f:
        cw = csv.writer(f)
        cw.writerow(["frame", "elapsed_sec", "bar_px"])
        cw.writerows(meta_rows)

    summary = {
        "video": str(out),
        "frames_csv": str(meta_csv),
        "size": [out_w, out_h],
        "target_fps": fps,
        "actual_fps": round(stats["written"] / total_sec, 2),
        "duration_sec": round(total_sec, 3),
        "max_gap_sec": round(max((b[1] - a[1] for a, b in zip(meta_rows, meta_rows[1:])), default=0.0), 4),
        "captured": stats["captured"],
        "written": stats["written"],
        "dropped": stats["dropped"],
        "track_cost_bar": track_cost_bar,
        "writer_error": stats["writer_error"],
    }
    meta_json = out.with_suffix(".meta.json")
    meta_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary["meta_json"] = str(meta_json)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_rec = sub.add_parser("record", help="Record game frames to MP4")
    p_rec.add_argument("--profile", help="Path to JSON calibration profile")
    p_rec.add_argument("--backend", choices=["win32", "mumu"], default=None)
    p_rec.add_argument("--title", default=None)
    p_rec.add_argument("--process", default=None)
    p_rec.add_argument("--mumu-root", default=None)
    p_rec.add_argument("--mumu-index", type=int, default=None)
    p_rec.add_argument("--out", required=True, help="Output MP4 path")
    p_rec.add_argument("--fps", type=float, default=60.0, help="Target recording FPS (default: 60)")
    p_rec.add_argument("--scale", type=float, default=1.0, help="Output resolution scale factor (default: 1.0)")
    p_rec.add_argument("--duration", type=float, default=None, help="Fixed duration in seconds")
    p_rec.add_argument("--stop-file", default=None, help="Stop cleanly when this file appears")
    p_rec.add_argument("--max-duration", type=float, default=600.0, help="Safety cap in seconds (default: 600)")
    p_rec.add_argument("--track-cost-bar", action="store_true", help="Also log cost bar width per frame")

    p_stop = sub.add_parser("stop", help="Create the stop-file to end a background recording cleanly")
    p_stop.add_argument("--stop-file", required=True)

    args = parser.parse_args()

    if args.cmd == "stop":
        sp = Path(args.stop_file)
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(f"stop {time.time()}\n", encoding="utf-8")
        print(json.dumps({"stop_file_created": str(sp)}, ensure_ascii=False))
        return

    prof = load_profile(args.profile) if args.profile else {}
    cfg = {
        "backend": args.backend or prof.get("backend", "win32"),
        "title": args.title or prof.get("window_title", "アークナイツ"),
        "process": args.process or prof.get("process_name"),
        "use_window_rect": bool(prof.get("use_window_rect", False)),
        "mumu_root": args.mumu_root or prof.get("mumu_root"),
        "dll_path": prof.get("dll_path"),
        "mumu_index": args.mumu_index if args.mumu_index is not None else int(prof.get("mumu_index", 0)),
        "mumu_display_id": int(prof.get("mumu_display_id", 0)),
        "mumu_flip_y": bool(prof.get("mumu_flip_y", True)),
        "mumu_channel_order": prof.get("mumu_channel_order", "RGBA"),
    }
    bar_box_rel = prof.get("cost_bar_box_rel", DEFAULT_BAR_BOX_REL)

    with open_backend(cfg) as be:
        summary = record_loop(
            capture_fn=be.capture_full,
            out_path=args.out,
            fps=args.fps,
            duration_sec=args.duration,
            stop_file=args.stop_file,
            max_duration_sec=args.max_duration,
            scale=args.scale,
            track_cost_bar=args.track_cost_bar,
            bar_box_rel=bar_box_rel,
            bar_threshold=int(prof.get("cost_bar_threshold", DEFAULT_BAR_THRESHOLD)),
        )
        print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
