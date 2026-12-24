"""Record a game capture stream with operation markers for compare_runs.Movie.

Use one fresh directory per encounter. capture must return independent RGB frames
and be safe to call from the recording thread. Never records desktop audio.
"""
from __future__ import annotations

import json
import math
import threading
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np

from ak_recorder import record_loop


class BattleRecording:
    def __init__(self, folder: Path, capture: Callable[[], np.ndarray], *,
                 fps: float = 30, scale: float = 1, max_seconds: float = 600,
                 track_cost_bar: bool = False):
        if not (1 <= fps <= 120 and 0 < scale <= 1 and math.isfinite(max_seconds) and max_seconds > 0):
            raise ValueError("invalid fps, scale or recording limit")
        self.folder = Path(folder)
        self._capture = capture
        self._lock = threading.Lock()
        self._shape = None
        self.fps, self.scale = fps, scale
        self.limit, self.track = max_seconds, track_cost_bar
        self.summary: dict[str, Any] | None = None
        self._error: Exception | None = None
        self._cancel = threading.Event()
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run, name="battle-capture")
        self._origin = 0.0

    def capture(self) -> np.ndarray:
        """Share the device's frame buffer with the foreground reader."""
        with self._lock:
            frame = self._capture()
            if frame.ndim != 3 or frame.shape[2] != 3 or frame.dtype != np.uint8:
                raise ValueError("expected a uint8 RGB frame")
            if self._shape is None:
                self._shape = frame.shape
            elif frame.shape != self._shape:
                raise ValueError("capture dimensions changed during recording")
            return frame

    def _started(self, origin: float) -> None:
        self._origin = origin
        self._ready.set()

    def _run(self) -> None:
        try:
            self.summary = record_loop(
                self.capture, self.folder / "battle.mp4", fps=self.fps, scale=self.scale,
                max_duration_sec=self.limit, cancel=self._cancel, on_started=self._started,
                track_cost_bar=self.track, queue_size=16)
            if self.summary["writer_error"]:
                raise RuntimeError(self.summary["writer_error"])
        except Exception as exc:
            self._error = exc
        finally:
            self._ready.set()

    def _check(self) -> None:
        if self._error is not None:
            raise RuntimeError(f"recording failed: {self._error}") from self._error

    def __enter__(self) -> BattleRecording:
        self.folder.mkdir(parents=True, exist_ok=False)
        (self.folder / "index.jsonl").touch(exist_ok=False)
        self._thread.start()
        try:
            if not self._ready.wait(10):
                raise TimeoutError("no first frame")
            self._check()
            return self
        except BaseException:
            self._cancel.set()
            self._thread.join()
            raise

    def mark(self, label: str, **details: Any) -> float:
        """Time of the caller's observation or request, not game confirmation."""
        now = time.perf_counter()
        self._check()
        if not self._origin or self._cancel.is_set() or now - self._origin >= self.limit or not self._thread.is_alive():
            raise RuntimeError("recording is inactive or reached its time limit")
        wall_s = round(now - self._origin, 6)
        row = {**details, "wall_s": wall_s, "label": label}
        with (self.folder / "index.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        return wall_s

    def close(self) -> None:
        self._cancel.set()
        self._thread.join()
        self._check()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
