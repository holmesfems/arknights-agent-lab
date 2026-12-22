"""Windows window detection, overlay safety check, screen capture, and input primitives.

Designed primarily for Google Play Games on PC (crosvm.exe), while keeping the
target window/process configurable via CLI flags or a JSON profile.

Usage examples:
  python scripts/ak_window.py info
  python scripts/ak_window.py info --restore
  python scripts/ak_window.py capture --out tmp/screen.png
  python scripts/ak_window.py check-point --rx 0.94 --ry 0.06
  python scripts/ak_window.py click --rx 0.94 --ry 0.06 --dry-run
"""

from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import os
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageGrab

# Make this process DPI aware so GetWindowRect / WindowFromPoint / SendInput
# all share consistent physical pixel coordinates across monitors.
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# Win32 constants
SW_RESTORE = 9
GA_ROOT = 2
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1

MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_VIRTUALDESK = 0x4000
MOUSEEVENTF_ABSOLUTE = 0x8000

KEYEVENTF_KEYUP = 0x0002


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wt.LONG),
        ("dy", wt.LONG),
        ("mouseData", wt.DWORD),
        ("dwFlags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wt.WORD),
        ("wScan", wt.WORD),
        ("dwFlags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wt.DWORD),
        ("wParamL", wt.WORD),
        ("wParamH", wt.WORD),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [
        ("type", wt.DWORD),
        ("u", _INPUT_UNION),
    ]


@dataclass
class WindowInfo:
    hwnd: int
    title: str
    pid: int
    process_name: str
    window_rect: list[int]  # [L, T, R, B]
    client_rect: list[int]  # [L, T, R, B] in screen coords
    minimized: bool

    def active_rect(self, use_window_rect: bool = False) -> list[int]:
        if use_window_rect:
            return self.window_rect
        l, t, r, b = self.client_rect
        if r - l > 100 and b - t > 100:
            return self.client_rect
        return self.window_rect


def get_process_name(pid: int) -> str:
    if not pid:
        return ""
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ""
    try:
        size = wt.DWORD(512)
        buf = ctypes.create_unicode_buffer(512)
        if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value)
        return ""
    finally:
        kernel32.CloseHandle(handle)


def get_window_title(hwnd: int) -> str:
    length = user32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def get_window_pid(hwnd: int) -> int:
    pid = wt.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return int(pid.value)


def get_window_info(hwnd: int) -> WindowInfo:
    wrect = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(wrect))

    crect = wt.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(crect))
    pt_tl = wt.POINT(crect.left, crect.top)
    pt_br = wt.POINT(crect.right, crect.bottom)
    user32.ClientToScreen(hwnd, ctypes.byref(pt_tl))
    user32.ClientToScreen(hwnd, ctypes.byref(pt_br))

    pid = get_window_pid(hwnd)
    return WindowInfo(
        hwnd=int(hwnd),
        title=get_window_title(hwnd),
        pid=pid,
        process_name=get_process_name(pid),
        window_rect=[int(wrect.left), int(wrect.top), int(wrect.right), int(wrect.bottom)],
        client_rect=[int(pt_tl.x), int(pt_tl.y), int(pt_br.x), int(pt_br.y)],
        minimized=bool(user32.IsIconic(hwnd)),
    )


def find_windows(
    title_prefix: str = "アークナイツ",
    process_name: str | None = None,
    include_minimized: bool = True,
) -> list[WindowInfo]:
    matches: list[WindowInfo] = []
    proc_filter = process_name.lower() if process_name else None

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def enum_cb(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        if not include_minimized and user32.IsIconic(hwnd):
            return True
        title = get_window_title(hwnd)
        if title_prefix and not title.startswith(title_prefix):
            return True
        info = get_window_info(hwnd)
        if proc_filter and info.process_name.lower() != proc_filter:
            return True
        matches.append(info)
        return True

    user32.EnumWindows(enum_cb, 0)
    return matches


def find_window(
    title_prefix: str = "アークナイツ",
    process_name: str | None = None,
    restore: bool = False,
) -> WindowInfo:
    matches = find_windows(title_prefix=title_prefix, process_name=process_name)
    if not matches:
        detail = f'title="{title_prefix}"'
        if process_name:
            detail += f', process="{process_name}"'
        raise RuntimeError(f"target window not found ({detail})")
    info = matches[0]
    if restore and info.minimized:
        user32.ShowWindow(info.hwnd, SW_RESTORE)
        time.sleep(0.25)
        info = get_window_info(info.hwnd)
    return info


def rel_to_screen(rect: list[int], rx: float, ry: float) -> tuple[int, int]:
    l, t, r, b = rect
    x = l + int(round((r - l) * rx))
    y = t + int(round((b - t) * ry))
    return x, y


def rel_box_to_screen(rect: list[int], box_rel: list[float]) -> tuple[int, int, int, int]:
    l, t, r, b = rect
    w, h = r - l, b - t
    x0 = l + int(round(w * box_rel[0]))
    y0 = t + int(round(h * box_rel[1]))
    x1 = l + int(round(w * box_rel[2]))
    y1 = t + int(round(h * box_rel[3]))
    return (x0, y0, x1, y1)


def inspect_point(x: int, y: int) -> dict[str, Any]:
    """Return window/process owning the screen coordinate (x, y) via WindowFromPoint."""
    pt = wt.POINT(int(x), int(y))
    hwnd_child = user32.WindowFromPoint(pt)
    if not hwnd_child:
        return {"x": x, "y": y, "hwnd": 0, "root_hwnd": 0, "title": "", "process_name": ""}
    hwnd_root = user32.GetAncestor(hwnd_child, GA_ROOT) or hwnd_child
    pid = get_window_pid(hwnd_root)
    return {
        "x": int(x),
        "y": int(y),
        "hwnd": int(hwnd_child),
        "root_hwnd": int(hwnd_root),
        "title": get_window_title(hwnd_root),
        "process_name": get_process_name(pid),
    }


def is_point_owned_by(x: int, y: int, target: WindowInfo) -> tuple[bool, dict[str, Any]]:
    hit = inspect_point(x, y)
    ok = (
        hit["root_hwnd"] == target.hwnd
        or hit["hwnd"] == target.hwnd
        or (
            bool(target.process_name)
            and hit["process_name"].lower() == target.process_name.lower()
            and hit["title"] == target.title
        )
    )
    return ok, hit


def grab_bbox(bbox: tuple[int, int, int, int]) -> np.ndarray:
    img = ImageGrab.grab(bbox=bbox, all_screens=True)
    return np.asarray(img)


def save_image(arr: np.ndarray, path: str | Path) -> Path:
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr.astype(np.uint8)).save(out_path)
    return out_path


def _to_virtual_abs(x: int, y: int) -> tuple[int, int]:
    vx = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
    vy = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
    vw = user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
    vh = user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)
    nx = int(round((x - vx) * 65535 / max(1, vw - 1)))
    ny = int(round((y - vy) * 65535 / max(1, vh - 1)))
    return nx, ny


def _send_mouse_events(events: list[tuple[int, int, int]]) -> None:
    arr = (INPUT * len(events))()
    for i, (dx, dy, flags) in enumerate(events):
        arr[i].type = INPUT_MOUSE
        arr[i].mi = MOUSEINPUT(dx=dx, dy=dy, mouseData=0, dwFlags=flags, time=0, dwExtraInfo=None)
    sent = user32.SendInput(len(events), arr, ctypes.sizeof(INPUT))
    if sent != len(events):
        raise OSError(f"SendInput sent {sent}/{len(events)} mouse events (UIPI/permission block?)")


def click_screen(
    x: int,
    y: int,
    hold_ms: float = 18.0,
    target: WindowInfo | None = None,
    verify_overlay: bool = True,
) -> dict[str, Any]:
    """Perform a left click at screen coordinates (x, y) using Win32 SendInput."""
    overlay_info: dict[str, Any] | None = None
    if verify_overlay and target is not None:
        ok, hit = is_point_owned_by(x, y, target)
        overlay_info = hit
        if not ok:
            raise RuntimeError(
                f"Point ({x}, {y}) is covered by another window: "
                f"process={hit['process_name']!r}, title={hit['title']!r} "
                f"(expected hwnd={target.hwnd}, process={target.process_name!r})"
            )

    nx, ny = _to_virtual_abs(x, y)
    move_flags = MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK
    _send_mouse_events([(nx, ny, move_flags), (nx, ny, move_flags | MOUSEEVENTF_LEFTDOWN)])
    if hold_ms > 0:
        precise_sleep_ms(hold_ms)
    _send_mouse_events([(nx, ny, move_flags | MOUSEEVENTF_LEFTUP)])
    return {"clicked": [int(x), int(y)], "overlay_check": overlay_info}


def interpolate_points(
    x0: int, y0: int, x1: int, y1: int, steps: int = 20
) -> list[tuple[int, int]]:
    n = max(1, int(steps))
    return [
        (
            int(round(x0 + (x1 - x0) * (i / n))),
            int(round(y0 + (y1 - y0) * (i / n))),
        )
        for i in range(1, n + 1)
    ]


def drag_screen(
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    duration_ms: float = 320.0,
    steps: int = 20,
    start_hold_ms: float = 30.0,
    end_hold_ms: float = 40.0,
    target: WindowInfo | None = None,
    verify_overlay: bool = True,
) -> dict[str, Any]:
    """Perform a smooth left-button drag from (x0, y0) to (x1, y1) via Win32 SendInput."""
    if verify_overlay and target is not None:
        for px, py in [(x0, y0), (x1, y1)]:
            ok, hit = is_point_owned_by(px, py, target)
            if not ok:
                raise RuntimeError(
                    f"Drag point ({px}, {py}) is covered by another window: "
                    f"process={hit['process_name']!r}, title={hit['title']!r}"
                )

    move_flags = MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK
    nx0, ny0 = _to_virtual_abs(x0, y0)
    _send_mouse_events([(nx0, ny0, move_flags), (nx0, ny0, move_flags | MOUSEEVENTF_LEFTDOWN)])
    if start_hold_ms > 0:
        precise_sleep_ms(start_hold_ms)

    pts = interpolate_points(x0, y0, x1, y1, steps=steps)
    step_ms = max(0.0, duration_ms / len(pts))
    for px, py in pts:
        nx, ny = _to_virtual_abs(px, py)
        _send_mouse_events([(nx, ny, move_flags)])
        if step_ms > 0:
            precise_sleep_ms(step_ms)

    if end_hold_ms > 0:
        precise_sleep_ms(end_hold_ms)
    nx1, ny1 = _to_virtual_abs(x1, y1)
    _send_mouse_events([(nx1, ny1, move_flags | MOUSEEVENTF_LEFTUP)])
    return {
        "dragged": [[int(x0), int(y0)], [int(x1), int(y1)]],
        "duration_ms": duration_ms,
        "steps": len(pts),
    }


def tap_vk(vk_code: int, hold_ms: float = 20.0) -> None:
    down = (INPUT * 1)()
    down[0].type = INPUT_KEYBOARD
    down[0].ki = KEYBDINPUT(wVk=vk_code, wScan=0, dwFlags=0, time=0, dwExtraInfo=None)
    up = (INPUT * 1)()
    up[0].type = INPUT_KEYBOARD
    up[0].ki = KEYBDINPUT(wVk=vk_code, wScan=0, dwFlags=KEYEVENTF_KEYUP, time=0, dwExtraInfo=None)
    if user32.SendInput(1, down, ctypes.sizeof(INPUT)) != 1:
        raise OSError("SendInput failed on key down")
    if hold_ms > 0:
        precise_sleep_ms(hold_ms)
    if user32.SendInput(1, up, ctypes.sizeof(INPUT)) != 1:
        raise OSError("SendInput failed on key up")


def precise_sleep_ms(ms: float) -> None:
    """Short-duration sleep using perf_counter for tighter step timing on Windows."""
    if ms <= 0:
        return
    target = time.perf_counter() + (ms / 1000.0)
    # Yield CPU while more than 12ms remain, then spin for sub-millisecond accuracy.
    while True:
        rem = target - time.perf_counter()
        if rem <= 0:
            break
        if rem > 0.015:
            time.sleep(0.005)


def load_profile(path: str | Path | None) -> dict[str, Any]:
    if not path:
        return {}
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Profile not found: {p}")
    return json.loads(p.read_text(encoding="utf-8-sig"))


def save_profile(path: str | Path, data: dict[str, Any]) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def _parse_rel_box(text: str) -> list[float]:
    vals = [float(v) for v in text.split(",")]
    if len(vals) != 4:
        raise argparse.ArgumentTypeError("expected 4 comma-separated floats: x0,y0,x1,y1")
    return vals


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--title", default="アークナイツ", help="Target window title prefix")
    parser.add_argument("--process", default=None, help="Optional target process name (e.g. crosvm.exe)")
    parser.add_argument("--use-window-rect", action="store_true", help="Use full window rect instead of client rect")
    parser.add_argument("--restore", action="store_true", help="Restore window if minimized")

    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("info", help="Print target window metadata as JSON")

    p_cap = sub.add_parser("capture", help="Capture the target window (or a relative sub-box)")
    p_cap.add_argument("--crop-rel", type=_parse_rel_box, help="Relative box x0,y0,x1,y1 in [0,1]")
    p_cap.add_argument("--out", required=True, help="Output image path")

    p_chk = sub.add_parser("check-point", help="Check whether a relative point hits the target window")
    p_chk.add_argument("--rx", type=float, required=True)
    p_chk.add_argument("--ry", type=float, required=True)

    p_clk = sub.add_parser("click", help="Click a relative coordinate inside the target window")
    p_clk.add_argument("--rx", type=float, required=True)
    p_clk.add_argument("--ry", type=float, required=True)
    p_clk.add_argument("--hold-ms", type=float, default=18.0)
    p_clk.add_argument("--force", action="store_true", help="Skip overlay ownership check")
    p_clk.add_argument("--dry-run", action="store_true", help="Check coordinate without clicking")

    args = parser.parse_args()
    win = find_window(title_prefix=args.title, process_name=args.process, restore=args.restore)
    rect = win.active_rect(use_window_rect=args.use_window_rect)

    if args.cmd == "info":
        out = asdict(win)
        out["active_rect"] = rect
        out["active_size"] = [rect[2] - rect[0], rect[3] - rect[1]]
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return

    if args.cmd == "capture":
        bbox = rel_box_to_screen(rect, args.crop_rel) if args.crop_rel else tuple(rect)
        arr = grab_bbox(bbox)
        saved = save_image(arr, args.out)
        print(json.dumps({"saved": str(saved), "bbox": list(bbox), "shape": list(arr.shape)}, ensure_ascii=False))
        return

    if args.cmd == "check-point":
        x, y = rel_to_screen(rect, args.rx, args.ry)
        ok, hit = is_point_owned_by(x, y, win)
        print(json.dumps({"ok": ok, "target_hwnd": win.hwnd, "hit": hit}, ensure_ascii=False, indent=2))
        if not ok:
            sys.exit(2)
        return

    if args.cmd == "click":
        x, y = rel_to_screen(rect, args.rx, args.ry)
        if args.dry_run:
            ok, hit = is_point_owned_by(x, y, win)
            print(json.dumps({"dry_run": True, "point": [x, y], "ok": ok, "hit": hit}, ensure_ascii=False, indent=2))
            return
        res = click_screen(x, y, hold_ms=args.hold_ms, target=win, verify_overlay=not args.force)
        print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
