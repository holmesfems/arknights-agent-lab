"""Unified backend abstraction for Arknights screen capture and input.

Supports two backends selected via profile JSON ("backend": "win32" | "mumu")
or CLI --backend flag:
- "win32": Win32 SendInput + ImageGrab (e.g. Google Play Games / crosvm.exe)
- "mumu":  MuMu nemu_ipc shared-memory capture & touch (external_renderer_ipc.dll)
"""

from __future__ import annotations

from typing import Any

import numpy as np

from ak_mumu import MuMuSession
from ak_window import (
    WindowInfo,
    click_screen,
    drag_screen,
    find_window,
    grab_bbox,
    is_point_owned_by,
    rel_box_to_screen,
    rel_to_screen,
)


def crop_relative(arr: np.ndarray, box_rel: list[float]) -> np.ndarray:
    h, w = arr.shape[:2]
    x0 = max(0, min(w, int(round(w * box_rel[0]))))
    y0 = max(0, min(h, int(round(h * box_rel[1]))))
    x1 = max(x0 + 1, min(w, int(round(w * box_rel[2]))))
    y1 = max(y0 + 1, min(h, int(round(h * box_rel[3]))))
    return arr[y0:y1, x0:x1]


class GameBackend:
    """Common interface for screen capture and relative-coordinate clicking."""

    name: str = "base"

    def __enter__(self) -> "GameBackend":
        return self

    def __exit__(self, _exc_type: Any, _exc: Any, _tb: Any) -> None:
        self.close()

    def close(self) -> None:
        pass

    def get_size(self) -> tuple[int, int]:
        raise NotImplementedError

    def capture_full(self) -> np.ndarray:
        raise NotImplementedError

    def capture_rel_box(self, box_rel: list[float]) -> np.ndarray:
        return crop_relative(self.capture_full(), box_rel)

    def rel_to_px(self, rx: float, ry: float) -> tuple[int, int]:
        w, h = self.get_size()
        return int(round(w * rx)), int(round(h * ry))

    def check_rel_point(self, rx: float, ry: float) -> tuple[bool, dict[str, Any]]:
        raise NotImplementedError

    def click_rel(self, rx: float, ry: float, hold_ms: float = 18.0, force: bool = False) -> dict[str, Any]:
        raise NotImplementedError

    def drag_rel(
        self,
        rx0: float,
        ry0: float,
        rx1: float,
        ry1: float,
        duration_ms: float = 320.0,
        steps: int = 20,
        start_hold_ms: float = 30.0,
        end_hold_ms: float = 40.0,
        force: bool = False,
    ) -> dict[str, Any]:
        raise NotImplementedError

    def describe(self) -> dict[str, Any]:
        raise NotImplementedError


class Win32Backend(GameBackend):
    name = "win32"

    def __init__(
        self,
        title: str = "アークナイツ",
        process: str | None = None,
        use_window_rect: bool = False,
        restore: bool = False,
    ) -> None:
        self.win: WindowInfo = find_window(title_prefix=title, process_name=process, restore=restore)
        self.use_window_rect = use_window_rect
        self.rect: list[int] = self.win.active_rect(use_window_rect=use_window_rect)

    def get_size(self) -> tuple[int, int]:
        l, t, r, b = self.rect
        return int(r - l), int(b - t)

    def capture_full(self) -> np.ndarray:
        return grab_bbox(tuple(self.rect))

    def capture_rel_box(self, box_rel: list[float]) -> np.ndarray:
        return grab_bbox(rel_box_to_screen(self.rect, box_rel))

    def check_rel_point(self, rx: float, ry: float) -> tuple[bool, dict[str, Any]]:
        x, y = rel_to_screen(self.rect, rx, ry)
        return is_point_owned_by(x, y, self.win)

    def click_rel(self, rx: float, ry: float, hold_ms: float = 18.0, force: bool = False) -> dict[str, Any]:
        x, y = rel_to_screen(self.rect, rx, ry)
        return click_screen(x, y, hold_ms=hold_ms, target=self.win, verify_overlay=not force)

    def drag_rel(
        self,
        rx0: float,
        ry0: float,
        rx1: float,
        ry1: float,
        duration_ms: float = 320.0,
        steps: int = 20,
        start_hold_ms: float = 30.0,
        end_hold_ms: float = 40.0,
        force: bool = False,
    ) -> dict[str, Any]:
        x0, y0 = rel_to_screen(self.rect, rx0, ry0)
        x1, y1 = rel_to_screen(self.rect, rx1, ry1)
        return drag_screen(
            x0,
            y0,
            x1,
            y1,
            duration_ms=duration_ms,
            steps=steps,
            start_hold_ms=start_hold_ms,
            end_hold_ms=end_hold_ms,
            target=self.win,
            verify_overlay=not force,
        )

    def describe(self) -> dict[str, Any]:
        w, h = self.get_size()
        return {
            "backend": self.name,
            "window_title": self.win.title,
            "process_name": self.win.process_name,
            "active_rect": self.rect,
            "size": [w, h],
        }


class MuMuBackend(GameBackend):
    name = "mumu"

    def __init__(
        self,
        mumu_root: str | None = None,
        dll_path: str | None = None,
        instance_index: int = 0,
        display_id: int = 0,
        flip_y: bool = True,
        channel_order: str = "RGBA",
    ) -> None:
        self.session = MuMuSession(
            mumu_root=mumu_root,
            dll_path=dll_path,
            instance_index=instance_index,
            display_id=display_id,
            flip_y=flip_y,
            channel_order=channel_order,
        )
        self.session.connect()
        self._size = self.session.get_display_size()

    def close(self) -> None:
        self.session.close()

    def get_size(self) -> tuple[int, int]:
        return self._size

    def capture_full(self) -> np.ndarray:
        arr = self.session.capture_rgb()
        self._size = (int(arr.shape[1]), int(arr.shape[0]))
        return arr

    def check_rel_point(self, rx: float, ry: float) -> tuple[bool, dict[str, Any]]:
        x, y = self.rel_to_px(rx, ry)
        return True, {
            "backend": "mumu",
            "x": x,
            "y": y,
            "display_id": self.session.display_id,
            "overlay_immune": True,
        }

    def click_rel(self, rx: float, ry: float, hold_ms: float = 18.0, force: bool = False) -> dict[str, Any]:
        x, y = self.rel_to_px(rx, ry)
        return self.session.tap_px(x, y, hold_ms=hold_ms)

    def drag_rel(
        self,
        rx0: float,
        ry0: float,
        rx1: float,
        ry1: float,
        duration_ms: float = 320.0,
        steps: int = 20,
        start_hold_ms: float = 30.0,
        end_hold_ms: float = 40.0,
        force: bool = False,
    ) -> dict[str, Any]:
        x0, y0 = self.rel_to_px(rx0, ry0)
        x1, y1 = self.rel_to_px(rx1, ry1)
        return self.session.drag_px(
            x0,
            y0,
            x1,
            y1,
            duration_ms=duration_ms,
            steps=steps,
            start_hold_ms=start_hold_ms,
            end_hold_ms=end_hold_ms,
        )

    def describe(self) -> dict[str, Any]:
        w, h = self.get_size()
        return {
            "backend": self.name,
            "mumu_root": self.session.mumu_root,
            "connected_path": self.session.connected_path,
            "instance_index": self.session.instance_index,
            "display_id": self.session.display_id,
            "size": [w, h],
        }


def open_backend(cfg: dict[str, Any], restore: bool = False) -> GameBackend:
    backend = str(cfg.get("backend", "win32")).lower()
    if backend == "mumu":
        return MuMuBackend(
            mumu_root=cfg.get("mumu_root"),
            dll_path=cfg.get("dll_path"),
            instance_index=int(cfg.get("mumu_index", 0)),
            display_id=int(cfg.get("mumu_display_id", 0)),
            flip_y=bool(cfg.get("mumu_flip_y", True)),
            channel_order=str(cfg.get("mumu_channel_order", "RGBA")),
        )
    if backend == "win32":
        return Win32Backend(
            title=cfg.get("title", "アークナイツ"),
            process=cfg.get("process"),
            use_window_rect=bool(cfg.get("use_window_rect", False)),
            restore=restore,
        )
    raise ValueError(f"Unknown backend {backend!r}; expected 'win32' or 'mumu'")
