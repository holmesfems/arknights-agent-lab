"""High-speed MuMu Player backend via nemu_ipc (external_renderer_ipc.dll).

Supports MuMu 5.0 (nx_main / nx_device) and MuMu Player 12 (shell/sdk).
Captures the emulator framebuffer directly via shared memory in milliseconds
without interference from desktop overlays, window focus, or MuMu key-guide HUDs.

Usage examples:
  python scripts/ak_mumu.py info
  python scripts/ak_mumu.py capture --out tmp/mumu_live.png
  python scripts/ak_mumu.py bench --count 20
  python scripts/ak_mumu.py tap --rx 0.945 --ry 0.065 --dry-run
"""

from __future__ import annotations

import argparse
import ctypes
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from ak_window import interpolate_points, precise_sleep_ms, save_image

DEFAULT_MUMU_ROOTS = [
    Path(r"C:\Program Files\Netease\MuMu"),
    Path(r"C:\Program Files\Netease\MuMuPlayer-12.0"),
    Path(r"C:\Program Files\Netease\MuMuPlayerGlobal-12.0"),
    Path(r"C:\Program Files\Netease\MuMu Player 12"),
]

DLL_REL_CANDIDATES = [
    Path("nx_main") / "sdk" / "external_renderer_ipc.dll",
    Path("nx_device") / "15.0" / "shell" / "sdk" / "external_renderer_ipc.dll",
    Path("nx_device") / "12.0" / "shell" / "sdk" / "external_renderer_ipc.dll",
    Path("shell") / "sdk" / "external_renderer_ipc.dll",
]


def discover_mumu_paths(mumu_root: str | Path | None = None) -> dict[str, Any]:
    """Locate MuMu installation root, external_renderer_ipc.dll, and connect path candidates."""
    roots = [Path(mumu_root)] if mumu_root else [p for p in DEFAULT_MUMU_ROOTS if p.exists()]
    if not roots:
        raise FileNotFoundError(
            "MuMu installation directory not found; pass --mumu-root PATH"
        )

    root = roots[0]
    dll_path: Path | None = None
    for rel in DLL_REL_CANDIDATES:
        cand = root / rel
        if cand.exists():
            dll_path = cand
            break
    if dll_path is None:
        found = list(root.rglob("external_renderer_ipc.dll"))
        if found:
            dll_path = found[0]
    if dll_path is None:
        raise FileNotFoundError(f"external_renderer_ipc.dll not found under {root}")

    # Build ordered connect path candidates (root first; MuMu 5.0 and 12.0 both accept install root)
    connect_candidates: list[Path] = []
    for cand in [root, root / "nx_main", dll_path.parent.parent]:
        if cand.exists() and cand not in connect_candidates:
            connect_candidates.append(cand)

    return {
        "mumu_root": str(root),
        "dll_path": str(dll_path),
        "connect_candidates": [str(p) for p in connect_candidates],
    }


def decode_rgba_framebuffer(
    raw: bytes | bytearray | memoryview,
    width: int,
    height: int,
    flip_y: bool = True,
    channel_order: str = "RGBA",
) -> np.ndarray:
    """Decode raw 4-channel framebuffer bytes into an HxWx3 RGB uint8 array."""
    expected = width * height * 4
    if len(raw) < expected:
        raise ValueError(f"Buffer too small: got {len(raw)}, expected {expected}")
    arr = np.frombuffer(raw, dtype=np.uint8, count=expected).reshape((height, width, 4))
    if flip_y:
        arr = arr[::-1, :, :]
    order = channel_order.upper()
    if order == "BGRA":
        rgb = arr[:, :, [2, 1, 0]]
    elif order == "RGBA":
        rgb = arr[:, :, :3]
    else:
        raise ValueError(f"Unsupported channel_order: {channel_order!r}")
    return np.ascontiguousarray(rgb)


class MuMuSession:
    """Managed nemu_ipc connection to a MuMu Player instance."""

    def __init__(
        self,
        mumu_root: str | Path | None = None,
        dll_path: str | Path | None = None,
        instance_index: int = 0,
        display_id: int = 0,
        flip_y: bool = True,
        channel_order: str = "RGBA",
    ) -> None:
        paths = discover_mumu_paths(mumu_root)
        self.mumu_root = paths["mumu_root"]
        self.dll_path = str(dll_path) if dll_path else paths["dll_path"]
        self.connect_candidates = paths["connect_candidates"]
        self.instance_index = int(instance_index)
        self.display_id = int(display_id)
        self.flip_y = bool(flip_y)
        self.channel_order = channel_order

        self._lib: ctypes.CDLL | None = None
        self._handle: int = 0
        self.connected_path: str | None = None
        self._buf: ctypes.Array[ctypes.c_ubyte] | None = None
        self._buf_dims: tuple[int, int] = (0, 0)

    def _load_lib(self) -> ctypes.CDLL:
        if self._lib is not None:
            return self._lib
        lib = ctypes.CDLL(self.dll_path)

        lib.nemu_connect.argtypes = [ctypes.c_wchar_p, ctypes.c_int]
        lib.nemu_connect.restype = ctypes.c_int

        lib.nemu_disconnect.argtypes = [ctypes.c_int]
        lib.nemu_disconnect.restype = None

        lib.nemu_capture_display.argtypes = [
            ctypes.c_int,
            ctypes.c_uint,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_int),
            ctypes.c_void_p,
        ]
        lib.nemu_capture_display.restype = ctypes.c_int

        lib.nemu_input_event_touch_down.argtypes = [
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
        ]
        lib.nemu_input_event_touch_down.restype = ctypes.c_int

        lib.nemu_input_event_touch_up.argtypes = [ctypes.c_int, ctypes.c_int]
        lib.nemu_input_event_touch_up.restype = ctypes.c_int

        lib.nemu_input_event_key_down.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
        lib.nemu_input_event_key_down.restype = ctypes.c_int

        lib.nemu_input_event_key_up.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
        lib.nemu_input_event_key_up.restype = ctypes.c_int

        self._lib = lib
        return lib

    def connect(self) -> int:
        if self._handle > 0:
            return self._handle
        lib = self._load_lib()
        for cand in self.connect_candidates:
            handle = int(lib.nemu_connect(cand, self.instance_index))
            if handle > 0:
                self._handle = handle
                self.connected_path = cand
                return handle
        raise RuntimeError(
            f"nemu_connect failed for index={self.instance_index} with paths={self.connect_candidates}"
        )

    def close(self) -> None:
        if self._lib is not None and self._handle > 0:
            try:
                self._lib.nemu_disconnect(self._handle)
            finally:
                self._handle = 0

    def __enter__(self) -> "MuMuSession":
        self.connect()
        return self

    def __exit__(self, _exc_type: Any, _exc: Any, _tb: Any) -> None:
        self.close()

    def get_display_size(self) -> tuple[int, int]:
        handle = self.connect()
        assert self._lib is not None
        w = ctypes.c_int(0)
        h = ctypes.c_int(0)
        ret = int(
            self._lib.nemu_capture_display(
                handle, self.display_id, 0, ctypes.byref(w), ctypes.byref(h), None
            )
        )
        if ret != 0 or w.value <= 0 or h.value <= 0:
            raise RuntimeError(
                f"nemu_capture_display(size probe) failed: ret={ret}, size=({w.value},{h.value})"
            )
        return int(w.value), int(h.value)

    def capture_rgb(self) -> np.ndarray:
        handle = self.connect()
        assert self._lib is not None
        if self._buf is None or self._buf_dims == (0, 0):
            w0, h0 = self.get_display_size()
            self._buf = (ctypes.c_ubyte * (w0 * h0 * 4))()
            self._buf_dims = (w0, h0)

        w_val, h_val = self._buf_dims
        w = ctypes.c_int(w_val)
        h = ctypes.c_int(h_val)
        ret = int(
            self._lib.nemu_capture_display(
                handle,
                self.display_id,
                w_val * h_val * 4,
                ctypes.byref(w),
                ctypes.byref(h),
                ctypes.cast(self._buf, ctypes.c_void_p),
            )
        )
        if ret != 0:
            # Resolution may have changed; re-probe once and retry.
            w0, h0 = self.get_display_size()
            self._buf = (ctypes.c_ubyte * (w0 * h0 * 4))()
            self._buf_dims = (w0, h0)
            w = ctypes.c_int(w0)
            h = ctypes.c_int(h0)
            ret = int(
                self._lib.nemu_capture_display(
                    handle,
                    self.display_id,
                    w0 * h0 * 4,
                    ctypes.byref(w),
                    ctypes.byref(h),
                    ctypes.cast(self._buf, ctypes.c_void_p),
                )
            )
            if ret != 0:
                raise RuntimeError(f"nemu_capture_display failed: ret={ret}")

        return decode_rgba_framebuffer(
            memoryview(self._buf),
            width=int(w.value),
            height=int(h.value),
            flip_y=self.flip_y,
            channel_order=self.channel_order,
        )

    def tap_px(self, x: int, y: int, hold_ms: float = 18.0) -> dict[str, Any]:
        handle = self.connect()
        assert self._lib is not None
        r1 = int(self._lib.nemu_input_event_touch_down(handle, self.display_id, int(x), int(y)))
        if r1 != 0:
            raise RuntimeError(f"nemu_input_event_touch_down failed: ret={r1}")
        if hold_ms > 0:
            precise_sleep_ms(hold_ms)
        r2 = int(self._lib.nemu_input_event_touch_up(handle, self.display_id))
        if r2 != 0:
            raise RuntimeError(f"nemu_input_event_touch_up failed: ret={r2}")
        return {"tapped": [int(x), int(y)], "display_id": self.display_id, "hold_ms": hold_ms}

    def tap_rel(self, rx: float, ry: float, hold_ms: float = 18.0) -> dict[str, Any]:
        w, h = self._buf_dims if self._buf_dims != (0, 0) else self.get_display_size()
        x = int(round(w * rx))
        y = int(round(h * ry))
        return self.tap_px(x, y, hold_ms=hold_ms)

    def drag_px(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        duration_ms: float = 320.0,
        steps: int = 20,
        start_hold_ms: float = 30.0,
        end_hold_ms: float = 40.0,
    ) -> dict[str, Any]:
        """Smooth touch drag via nemu_ipc (useful for gacha zipper & operator deployment)."""
        handle = self.connect()
        assert self._lib is not None
        r = int(self._lib.nemu_input_event_touch_down(handle, self.display_id, int(x0), int(y0)))
        if r != 0:
            raise RuntimeError(f"nemu_input_event_touch_down (start) failed: ret={r}")
        if start_hold_ms > 0:
            precise_sleep_ms(start_hold_ms)

        pts = interpolate_points(x0, y0, x1, y1, steps=steps)
        step_ms = max(0.0, duration_ms / len(pts))
        for px, py in pts:
            r = int(self._lib.nemu_input_event_touch_down(handle, self.display_id, int(px), int(py)))
            if r != 0:
                self._lib.nemu_input_event_touch_up(handle, self.display_id)
                raise RuntimeError(f"nemu_input_event_touch_down (move) failed: ret={r}")
            if step_ms > 0:
                precise_sleep_ms(step_ms)

        if end_hold_ms > 0:
            precise_sleep_ms(end_hold_ms)
        r_up = int(self._lib.nemu_input_event_touch_up(handle, self.display_id))
        if r_up != 0:
            raise RuntimeError(f"nemu_input_event_touch_up failed: ret={r_up}")
        return {
            "dragged": [[int(x0), int(y0)], [int(x1), int(y1)]],
            "display_id": self.display_id,
            "duration_ms": duration_ms,
            "steps": len(pts),
        }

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
    ) -> dict[str, Any]:
        w, h = self._buf_dims if self._buf_dims != (0, 0) else self.get_display_size()
        return self.drag_px(
            int(round(w * rx0)),
            int(round(h * ry0)),
            int(round(w * rx1)),
            int(round(h * ry1)),
            duration_ms=duration_ms,
            steps=steps,
            start_hold_ms=start_hold_ms,
            end_hold_ms=end_hold_ms,
        )

    def key_tap(self, key_code: int, hold_ms: float = 20.0) -> None:
        handle = self.connect()
        assert self._lib is not None
        r1 = int(self._lib.nemu_input_event_key_down(handle, self.display_id, int(key_code)))
        if r1 != 0:
            raise RuntimeError(f"nemu_input_event_key_down failed: ret={r1}")
        if hold_ms > 0:
            precise_sleep_ms(hold_ms)
        r2 = int(self._lib.nemu_input_event_key_up(handle, self.display_id, int(key_code)))
        if r2 != 0:
            raise RuntimeError(f"nemu_input_event_key_up failed: ret={r2}")


def _parse_rel_box(text: str) -> list[float]:
    vals = [float(v) for v in text.split(",")]
    if len(vals) != 4:
        raise argparse.ArgumentTypeError("expected 4 comma-separated floats: x0,y0,x1,y1")
    return vals


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mumu-root", default=None, help="MuMu installation directory")
    parser.add_argument("--dll-path", default=None, help="Explicit path to external_renderer_ipc.dll")
    parser.add_argument("--index", type=int, default=0, help="MuMu instance index (default: 0)")
    parser.add_argument("--display-id", type=int, default=0, help="Display ID (default: 0)")
    parser.add_argument("--no-flip-y", action="store_true", help="Disable vertical flip")
    parser.add_argument("--channel-order", default="RGBA", choices=["RGBA", "BGRA"])

    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("info", help="Test nemu_ipc connection and report display size")

    p_cap = sub.add_parser("capture", help="Capture framebuffer to image")
    p_cap.add_argument("--crop-rel", type=_parse_rel_box, help="Relative crop x0,y0,x1,y1")
    p_cap.add_argument("--out", required=True)

    p_bench = sub.add_parser("bench", help="Benchmark capture latency over N frames")
    p_bench.add_argument("--count", type=int, default=20)

    p_tap = sub.add_parser("tap", help="Send a touch tap at relative coordinates")
    p_tap.add_argument("--rx", type=float, required=True)
    p_tap.add_argument("--ry", type=float, required=True)
    p_tap.add_argument("--hold-ms", type=float, default=18.0)
    p_tap.add_argument("--dry-run", action="store_true")

    p_drag = sub.add_parser("drag", help="Send a smooth touch drag between relative coordinates")
    p_drag.add_argument("--x0", type=float, required=True)
    p_drag.add_argument("--y0", type=float, required=True)
    p_drag.add_argument("--x1", type=float, required=True)
    p_drag.add_argument("--y1", type=float, required=True)
    p_drag.add_argument("--duration-ms", type=float, default=320.0)
    p_drag.add_argument("--steps", type=int, default=20)
    p_drag.add_argument("--start-hold-ms", type=float, default=30.0)
    p_drag.add_argument("--end-hold-ms", type=float, default=40.0)
    p_drag.add_argument("--dry-run", action="store_true")

    args = parser.parse_args()
    with MuMuSession(
        mumu_root=args.mumu_root,
        dll_path=args.dll_path,
        instance_index=args.index,
        display_id=args.display_id,
        flip_y=not args.no_flip_y,
        channel_order=args.channel_order,
    ) as sess:
        if args.cmd == "info":
            w, h = sess.get_display_size()
            print(
                json.dumps(
                    {
                        "mumu_root": sess.mumu_root,
                        "dll_path": sess.dll_path,
                        "connected_path": sess.connected_path,
                        "instance_index": sess.instance_index,
                        "display_id": sess.display_id,
                        "display_size": [w, h],
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return

        if args.cmd == "capture":
            t0 = time.perf_counter()
            arr = sess.capture_rgb()
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            if args.crop_rel:
                h, w = arr.shape[:2]
                x0 = max(0, min(w, int(round(w * args.crop_rel[0]))))
                y0 = max(0, min(h, int(round(h * args.crop_rel[1]))))
                x1 = max(x0 + 1, min(w, int(round(w * args.crop_rel[2]))))
                y1 = max(y0 + 1, min(h, int(round(h * args.crop_rel[3]))))
                arr = arr[y0:y1, x0:x1]
            saved = save_image(arr, args.out)
            print(
                json.dumps(
                    {
                        "saved": str(saved),
                        "shape": list(arr.shape),
                        "capture_ms": round(elapsed_ms, 2),
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return

        if args.cmd == "bench":
            # Warmup 1 frame to allocate buffer
            arr = sess.capture_rgb()
            times: list[float] = []
            for _ in range(args.count):
                t0 = time.perf_counter()
                arr = sess.capture_rgb()
                times.append((time.perf_counter() - t0) * 1000.0)
            arr_t = np.array(times)
            print(
                json.dumps(
                    {
                        "frames": args.count,
                        "shape": list(arr.shape),
                        "min_ms": round(float(arr_t.min()), 2),
                        "avg_ms": round(float(arr_t.mean()), 2),
                        "p95_ms": round(float(np.percentile(arr_t, 95)), 2),
                        "max_ms": round(float(arr_t.max()), 2),
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return

        if args.cmd == "tap":
            w, h = sess.get_display_size()
            x, y = int(round(w * args.rx)), int(round(h * args.ry))
            if args.dry_run:
                print(
                    json.dumps(
                        {"dry_run": True, "display_size": [w, h], "point": [x, y]},
                        ensure_ascii=False,
                        indent=2,
                    )
                )
                return
            res = sess.tap_px(x, y, hold_ms=args.hold_ms)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return

        if args.cmd == "drag":
            w, h = sess.get_display_size()
            p0 = [int(round(w * args.x0)), int(round(h * args.y0))]
            p1 = [int(round(w * args.x1)), int(round(h * args.y1))]
            if args.dry_run:
                print(
                    json.dumps(
                        {
                            "dry_run": True,
                            "display_size": [w, h],
                            "start": p0,
                            "end": p1,
                            "duration_ms": args.duration_ms,
                            "steps": args.steps,
                        },
                        ensure_ascii=False,
                        indent=2,
                    )
                )
                return
            res = sess.drag_px(
                p0[0],
                p0[1],
                p1[0],
                p1[1],
                duration_ms=args.duration_ms,
                steps=args.steps,
                start_hold_ms=args.start_hold_ms,
                end_hold_ms=args.end_hold_ms,
            )
            print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
