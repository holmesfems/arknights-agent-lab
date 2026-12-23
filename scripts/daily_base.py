"""Daily base (基建) maintenance (MuMu CN client, 1600x900).

Flow (each step stops the whole run on an unexpected screen):
1. Warehouse: read the 赤金 (Pure Gold) count.
2. Enter the base, open 待办事项 (🔔) and take everything that is collected in place
   (可收获 / 订单交付 / 干员信赖 / 材料产出), then 队列轮换 and 干员休整.
3. Drones: 赤金 >= 500 -> trade post (無人機協助 on each order until drones or
   order slots run out); otherwise -> the factory that makes 赤金 (max drones).
4. Reception room: send duplicate clues (快捷传递重复线索), send more held clues to
   friends until the inventory is down to CLUE_KEEP, receive clues from friends,
   claim the daily clue.
5. Leave the base (quick-nav -> 首页 -> confirm).

Not done (reported only): 专精训练 (mastery; consumes materials), 线索 placement /
clue exchange, the visit-credit board.

Safety: only standard taps on recognised screens. Nothing is tapped on an
unknown screen; the run stops with exit code 2 and a screenshot.

Usage:
  python scripts/daily_base.py --profile knowledge/profiles/mumu-cn.json
  python scripts/daily_base.py --skip-drones --skip-clues     # bar + leave only
  python scripts/daily_base.py read-gold                       # from the home screen

Exit codes: 0 done, 1 error, 2 needs attention.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Sequence

import cv2
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from cv_files import read_image, write_image
from daily_farm import (  # noqa: E402
    REF_H,
    REF_W,
    TEMPLATE_DIR,
    NeedsAttention,
    Ocr,
    ScreenDetector,
    WinOcr,
    load_cfg,
    to_ref_bgr,
    vote,
)

GOLD_FOR_TRADE = 500  # user policy: 赤金 >= 500 -> trade post, else 赤金 factory
CLUE_KEEP = 6  # send held clues until the inventory is at most this
MAX_TRADE_ASSISTS = 10
MAX_MANUAL_CLUE_SENDS = 6
SEEN_THRESHOLD = 0.85
LABEL_THRESHOLD = 0.9

# Tap targets (px, 1600x900). Verified 2026-12-07.
TAP = {
    "home_base": (1185, 790),
    "home_warehouse": (1490, 790),
    "warehouse_all_tab": (700, 50),
    "back": (55, 48),
    "bell": (1530, 115),
    "bar_blank": (800, 120),  # closes the 待办事项 bar; base stays zoomed out
    "item_dialog_ok": (800, 800),
    "room_panel_trade": (450, 780),
    "room_panel_factory": (330, 780),
    "room_panel_clue": (400, 840),
    "drone_max": (1200, 420),
    "drone_confirm": (1183, 728),
    "factory_drone": (1527, 673),
    "clue_daily_open": (1500, 220),
    "clue_receive_open": (1500, 345),
    "clue_give_open": (1500, 460),
    "clue_quick_send": (270, 857),
    "clue_first_held": (300, 300),
    "clue_give_close": (1555, 45),
    "clue_receive_all": (1330, 857),
    "clue_daily_claim": (1005, 720),
    "clue_daily_close": (1237, 127),
    "clue_quick_place": (1490, 818),
    "clue_unlock": (850, 813),
    "nav_home_button": (335, 47),
    "nav_home_item": (115, 300),
    "leave_confirm": (1053, 618),
}
FACTORY_LIST_Y0, FACTORY_LIST_DY, FACTORY_LIST_X = 267, 102.5, 140
FRIEND_SEND_Y = (355, 545, 730, 165)  # send buttons of the 4 friend rows (2nd row first)

BAR_ROW = (0, 830, REF_W, REF_H)
BAR_COLLECT = ("collect_products", "deliver_orders", "collect_trust", "collect_materials")
BAR_POINTERS = ("fatigue", "clues", "mastery")  # only highlight a facility
DRONE_ROW = (330, 585, REF_W, 650)
CLUE_DAILY_BUTTON = (890, 695, 1125, 750)
CLUE_QUICK_PLACE_BUTTON = (1395, 795, 1590, 845)  # orange while held clues fit empty board slots
CLUE_UNLOCK_BUTTON = (760, 785, 1000, 840)  # grey 6/7 (mean ~143) -> white 7/7 (mean ~225)
CLUE_UNLOCK_BRIGHT = 190
CLUE_EXCHANGE_ORANGE = 0.08  # the orange "线索交流开启中" line replaces the button while it runs (~0.17)

OCR_BOXES = {
    # rel. to the icon box; tight crops lose digits ("9" for 963), so only the wider ones
    "gold": [((50, 80, 145, 138), 3, "plain"), ((50, 80, 145, 138), 3, "bw"), ((50, 80, 145, 138), 3, "max"),
             ((40, 75, 150, 145), 3, "bw"), ((40, 75, 150, 145), 3, "max")],
    # "/250" is grey: only the plain crops keep the whole fraction.
    "drones": [((955, 22, 1085, 72), 3, "plain"), ((955, 22, 1085, 72), 4, "plain"), ((960, 25, 1080, 70), 4, "plain")],
    "clue_count": [((355, 18, 512, 62), 3, "plain"), ((420, 18, 512, 62), 3, "max"), ((420, 18, 512, 62), 3, "bw")],
}


MIN_VOTES = {"gold": 2}


# ----------------------------------------------------------------------------- pure helpers


_ZERO_LOOKALIKES = str.maketrans({"の": "0", "Ø": "0", "ø": "0", "〇": "0", "O": "0", "o": "0"})


def normalize_digits(text: str) -> str:
    """The base UI draws 0 as a slashed zero; Japanese OCR reads it as 'の'."""
    return text.translate(_ZERO_LOOKALIKES).replace(" ", "")


def parse_fraction(text: str) -> tuple[int, int] | None:
    m = re.search(r"(\d{1,3})/(\d{1,3})", normalize_digits(text))
    if not m:
        return None
    n, cap = int(m.group(1)), int(m.group(2))
    return (n, cap) if n <= cap else None


def parse_numerator(text: str) -> int | None:
    """'249/25' -> 249: the grey cap is often cut short, the number before '/' is what counts."""
    m = re.search(r"(\d{1,3})/", normalize_digits(text))
    return int(m.group(1)) if m else None


def parse_count(text: str) -> int | None:
    digits = re.sub(r"[^\d]", "", normalize_digits(text))
    return int(digits) if digits and len(digits) <= 6 else None


def drone_target(gold: int | None) -> str | None:
    if gold is None:
        return None
    return "trade" if gold >= GOLD_FOR_TRADE else "factory"


def ocr_image(bgr: np.ndarray, box: tuple[int, int, int, int], scale: int, mode: str) -> np.ndarray:
    x0, y0, x1, y1 = box
    crop = cv2.resize(bgr[y0:y1, x0:x1], None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    if mode == "plain":
        return crop
    gray = crop.max(axis=2) if mode == "max" else cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)  # max: keeps orange digits
    _, bw = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)
    bw = cv2.copyMakeBorder(bw, 30, 30, 60, 60, cv2.BORDER_CONSTANT, value=255)
    return cv2.cvtColor(bw, cv2.COLOR_GRAY2BGR)


def find_all(bgr: np.ndarray, tpl: np.ndarray, region: tuple[int, int, int, int], th: float) -> list[tuple[float, int, int]]:
    """All matches (score, cx, cy) in region, strongest first, deduplicated within the template size."""
    x0, y0, x1, y1 = region
    reg = bgr[y0:y1, x0:x1]
    th_, tw = tpl.shape[:2]
    if reg.shape[0] < th_ or reg.shape[1] < tw:
        return []
    res = np.nan_to_num(cv2.matchTemplate(reg, tpl, cv2.TM_CCOEFF_NORMED))
    ys, xs = np.where(res >= th)
    cands = sorted(((float(res[y, x]), int(x), int(y)) for y, x in zip(ys, xs)), reverse=True)
    out: list[tuple[float, int, int]] = []
    for s, x, y in cands:
        cx, cy = x0 + x + tw // 2, y0 + y + th_ // 2
        if all(abs(cx - ox) > tw // 2 or abs(cy - oy) > th_ // 2 for _, ox, oy in out):
            out.append((s, cx, cy))
    return out


def orange_ratio(bgr: np.ndarray, box: tuple[int, int, int, int]) -> float:
    x0, y0, x1, y1 = box
    hsv = cv2.cvtColor(bgr[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    h, sat, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    return float(((h > 5) & (h < 25) & (sat > 150) & (v > 180)).mean())


def mean_brightness(bgr: np.ndarray, box: tuple[int, int, int, int]) -> float:
    x0, y0, x1, y1 = box
    return float(bgr[y0:y1, x0:x1].mean())


def blue_ratio(bgr: np.ndarray, box: tuple[int, int, int, int]) -> float:
    x0, y0, x1, y1 = box
    reg = bgr[y0:y1, x0:x1].astype(int)
    b, g, r = reg[..., 0], reg[..., 1], reg[..., 2]
    return float(((b > 150) & (r < 90) & (b > g)).mean())


# ----------------------------------------------------------------------------- runner


@dataclass
class BaseResult:
    status: str = "ok"
    reason: str = ""
    gold: int | None = None
    drone_target: str | None = None
    drones_before: int | None = None
    drones_after: int | None = None
    trade_assists: int = 0
    factory_assisted: bool = False
    bar_collected: list[str] = field(default_factory=list)
    shift_done: list[str] = field(default_factory=list)
    pointers_left: list[str] = field(default_factory=list)
    clues_quick_sent: int = 0
    clues_manual_sent: int = 0
    clue_count_end: int | None = None
    clues_received: bool = False
    daily_clue: str = "not_tried"
    clues_placed: bool = False
    clue_exchange: str = "not_tried"  # started / running / not_ready / not_tried
    bar_collected_after_drones: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    screenshots: list[str] = field(default_factory=list)


class ScreenRunner:
    """Tap / capture / wait primitives shared by the daily_* runners.

    Subclasses set TAP (named tap targets) and self.result (needs .screenshots)."""

    TAP: dict[str, tuple[int, int]] = {}

    def __init__(
        self,
        be: Any,
        ocr: Ocr,
        detector: ScreenDetector,
        save_dir: Path | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        poll_s: float = 0.7,
    ) -> None:
        self.be, self.ocr, self.det = be, ocr, detector
        self.save_dir, self.sleep, self.clock, self.poll_s = save_dir, sleep, clock, poll_s
        self.log: list[str] = []

    def tap(self, key: str, xy: tuple[int, int] | None = None) -> None:
        x, y = xy if xy is not None else self.TAP[key]
        self.log.append(f"tap {key} ({x},{y})")
        self.be.click_rel(x / REF_W, y / REF_H)

    def frame(self) -> np.ndarray:
        return to_ref_bgr(self.be.capture_full())

    def snapshot(self, bgr: np.ndarray, name: str) -> None:
        if self.save_dir is None:
            return
        self.save_dir.mkdir(parents=True, exist_ok=True)
        p = self.save_dir / f"{len(self.result.screenshots):02d}_{name}.png"
        write_image(p, bgr)
        self.result.screenshots.append(str(p))

    def seen(self, bgr: np.ndarray, name: str) -> bool:
        return self.det.score(bgr, name) >= SEEN_THRESHOLD

    def wait_seen(self, names: Sequence[str], timeout_s: float, optional: bool = False) -> tuple[str | None, np.ndarray]:
        t0 = self.clock()
        while True:
            bgr = self.frame()
            for n in names:
                if self.seen(bgr, n):
                    return n, bgr
            if self.clock() - t0 > timeout_s:
                if optional:
                    return None, bgr
                self.snapshot(bgr, f"timeout_{'_'.join(names)}")
                raise NeedsAttention(f"waited {timeout_s:.0f}s for {list(names)}; screen not recognised")
            self.sleep(self.poll_s)

    def tap_expect(
        self, key: str, expect: Sequence[str], source: str, xy: tuple[int, int] | None = None,
        tries: int = 3, timeout_s: float = 5.0, optional: bool = False,
    ) -> tuple[str | None, np.ndarray]:
        """Tap and wait for `expect`. A tap swallowed by the network overlay
        ("正在提交反馈至神经…") is retried, but only while `source` is still on screen."""
        for i in range(tries):
            self.tap(key, xy)
            name, bgr = self.wait_seen(expect, timeout_s, optional=True)
            if name:
                return name, bgr
            if not self.seen(bgr, source):
                break  # something else is showing: never tap blindly again
            self.log.append(f"retry {key} ({i + 1})")
        if optional:
            return None, bgr
        self.snapshot(bgr, f"no_{'_'.join(expect)}")
        raise NeedsAttention(f"{key}: {list(expect)} did not appear")



class DailyBase(ScreenRunner):
    TAP = TAP

    def __init__(self, be: Any, ocr: Ocr, detector: ScreenDetector, save_dir: Path | None = None,
                 template_dir: Path = TEMPLATE_DIR, **kw: Any) -> None:
        super().__init__(be, ocr, detector, save_dir, **kw)
        self.bar = {p.stem: read_image(p) for p in sorted((template_dir / "base_bar").glob("*.png"))}
        self.tiles = {n: read_image(template_dir / f"{n}.png") for n in ("tile_trade", "tile_factory", "tile_reception")}
        self.result = BaseResult()

    def read(self, key: str, bgr: np.ndarray, parse: Callable[[str], Any], offset: tuple[int, int] = (0, 0)) -> Any:
        """OCR every variant of `key` and vote (gold decides where drones go: needs 2 agreeing reads)."""
        ox, oy = offset
        imgs = [ocr_image(bgr, (x0 + ox, y0 + oy, x1 + ox, y1 + oy), s, m) for (x0, y0, x1, y1), s, m in OCR_BOXES[key]]
        return vote([parse(t) for t in self.ocr.read(imgs)], MIN_VOTES.get(key, 1))

    def read_drones(self, bgr: np.ndarray) -> int | None:
        return self.read("drones", bgr, parse_numerator)

    def read_clue_count(self, bgr: np.ndarray) -> int | None:
        frac = self.read("clue_count", bgr, lambda t: (f := parse_fraction(t)) and f[1] == 10 and f or None)
        return frac[0] if frac else None

    def bar_labels(self, bgr: np.ndarray) -> dict[str, tuple[int, int]]:
        out = {}
        for name, tpl in self.bar.items():
            hits = find_all(bgr, tpl, BAR_ROW, LABEL_THRESHOLD)
            if hits:
                out[name] = (hits[0][1], hits[0][2])
        return out

    # -- steps
    def read_gold(self) -> int | None:
        self.wait_seen(["home"], 10)
        self.sleep(1.5)
        self.tap("home_warehouse")
        self.sleep(2.5)
        self.tap("warehouse_all_tab")
        _, bgr = self.wait_seen(["warehouse"], 10)
        gold = None
        x0, y0, x1, y1 = self.det.boxes["pure_gold_icon"]
        for _ in range(6):  # the item grid slides in after the tab switch (live: missed once)
            self.sleep(1.0)
            bgr = self.frame()
            hits = find_all(bgr, self.det.templates["pure_gold_icon"], (0, 90, REF_W, REF_H), SEEN_THRESHOLD)
            if hits:
                _, cx, cy = hits[0]
                gold = self.read("gold", bgr, parse_count, offset=(cx - (x1 - x0) // 2, cy - (y1 - y0) // 2))
                if gold is not None:
                    break
        if gold is None:
            self.snapshot(bgr, "gold_unreadable")
            self.result.notes.append("赤金 not found / unreadable in the warehouse")
        self.tap("back")
        self.wait_seen(["home"], 10)
        return gold

    def enter_base(self) -> None:
        scr, _ = self.wait_seen(["home", "base"], 10)
        if scr == "home":
            self.sleep(1.5)  # the home screen ignores taps while it is still sliding in
            self.tap_expect("home_base", ["base"], "home", timeout_s=20)
            self.sleep(2.0)  # arrival toasts

    def seen(self, bgr: np.ndarray, name: str) -> bool:
        if super().seen(bgr, name):
            return True
        if name != "base":
            return False
        # The last rest action removes the bell. Check the blue 进驻总览
        # button AND a facility on the zoomed-out map, not just a missing bell.
        blue = cv2.inRange(bgr[110:190, 30:290], (125, 95, 25), (175, 145, 80))
        return bool(cv2.countNonZero(blue) > blue.size * 0.6 and
                    find_all(bgr, self.tiles["tile_factory"], (0, 90, 800, 830), SEEN_THRESHOLD))

    def open_bar(self) -> np.ndarray | None:
        # The bell drops below the EMERGENCY banner when one is shown: tap where it is.
        frame = self.frame()
        if self.seen(frame, "todo_bar"):
            return frame
        xy = self.det.locate(frame, "base")
        if xy is None:
            if self.seen(frame, "base"):
                return None
            self.snapshot(frame, "unknown_before_bell")
            raise NeedsAttention("base not recognised before opening 待办事项")
        _, bgr = self.tap_expect("bell", ["todo_bar"], "base", xy=xy)
        # The bar header can appear before its moving labels settle.
        self.sleep(0.6)
        return self.frame()

    def collect_bar(self, bgr: np.ndarray, collected: list[str]) -> np.ndarray | None:
        """Tap every collect label of the open bar; returns the frame with the bar open (None: it closed)."""
        for _ in range(12):
            bgr = self.settled_bar(bgr)
            if bgr is None:
                return None
            labels = self.bar_labels(bgr)
            todo = [n for n in BAR_COLLECT if n in labels]
            if not todo:
                break
            self.tap(todo[0], labels[todo[0]])
            collected.append(todo[0])
            self.sleep(2.0)
            bgr = self.frame()
            if self.seen(bgr, "item_dialog"):
                self.tap("item_dialog_ok")
                self.sleep(1.5)
                bgr = self.frame()
        else:
            raise NeedsAttention("too many collection attempts in 待办事项")
        return bgr

    def settled_bar(self, bgr: np.ndarray, pressed: str | None = None) -> np.ndarray | None:
        """Wait out network overlays and sliding buttons. Never repeat a rotation."""
        start = self.clock()
        previous = None
        while self.clock() - start < 10:
            elapsed = self.clock() - start
            if self.seen(bgr, "todo_bar"):
                labels = self.bar_labels(bgr)
                # A header alone can precede the buttons by several frames.
                if (labels == previous and (pressed is None or pressed not in labels)
                        and (labels or elapsed >= 3)
                        and ("fatigue" not in labels or "rotate_queue" in labels or elapsed >= 3)
                        and (pressed != "rotate_queue" or "rest" in labels or elapsed >= 5)):
                    return bgr
                previous = labels
            else:
                previous = None
                if elapsed >= 2 and self.seen(bgr, "base"):
                    if self.det.locate(bgr, "base") is None:
                        return None
                    reopened = self.open_bar()
                    if reopened is None:
                        break
                    bgr = reopened
                    continue
            self.sleep(self.poll_s)
            bgr = self.frame()
        self.snapshot(bgr, "unconfirmed_" + (pressed or "bar"))
        raise NeedsAttention(f"could not confirm {pressed or '待办事项'}")

    def do_bar(self, shift: bool, after_drones: bool = False) -> None:
        bgr = self.open_bar()
        if bgr is None:
            return
        collected = self.result.bar_collected_after_drones if after_drones else self.result.bar_collected
        bgr = self.collect_bar(bgr, collected)
        if bgr is None:
            self.result.pointers_left = []
            return
        if shift:
            for name in ("rotate_queue", "rest"):
                labels = self.bar_labels(bgr)
                if name in labels and name not in self.result.shift_done:
                    self.tap(name, labels[name])
                    self.sleep(1.0)
                    bgr = self.settled_bar(self.frame(), name)
                    self.result.shift_done.append(name)
                    if bgr is None:
                        self.result.pointers_left = []
                        return
        self.result.pointers_left = [n for n in self.bar_labels(bgr) if n in BAR_POINTERS]
        if shift and "fatigue" in self.result.pointers_left:
            self.snapshot(bgr, "fatigue_remaining")
        if after_drones:
            self.tap("bar_blank")
            self.sleep(1.5)

    def overview(self) -> dict[str, list[tuple[float, int, int]]]:
        """Open + close the bar (zooms the base out to show every facility), then find tiles."""
        name, _ = self.wait_seen(["todo_bar", "base"], 15)  # the bell can also match with the bar open
        if name == "todo_bar" or self.open_bar() is not None:
            self.tap("bar_blank")
            self.sleep(1.5)
        for _ in range(4):  # the zoom-out animation can still be running (live: reception missed once)
            bgr = self.frame()
            tiles = {n: find_all(bgr, t, (0, 90, REF_W, 830), SEEN_THRESHOLD) for n, t in self.tiles.items()}
            if all(tiles.values()):
                break
            self.sleep(1.0)
        self.log.append("tiles " + ", ".join(f"{n}:{len(v)}" for n, v in tiles.items()))
        if not any(tiles.values()):
            self.snapshot(bgr, "overview_no_tiles")
        return tiles

    def back_to_base(self) -> None:
        for _ in range(3):
            self.tap("back")
            name, _ = self.wait_seen(["base"], 4, optional=True)
            if name:
                return
        _, bgr = self.wait_seen(["base"], 1)  # raises

    def drone_dialog_max(self) -> None:
        self.tap("drone_max")
        self.sleep(0.8)
        self.tap("drone_confirm")
        self.sleep(3.0)

    def drones_trade(self, tile: tuple[int, int]) -> None:
        self.tap_expect("tile_trade", ["trade_post"], "base", xy=tile)
        self.sleep(1.0)
        self.tap_expect("room_panel_trade", ["trade_orders"], "trade_post")
        drones = None
        for _ in range(3):  # the order screen slides in; the counter can be mid-animation
            self.sleep(1.0)
            bgr = self.frame()
            drones = self.read_drones(bgr)
            if drones is not None:
                break
        self.result.drones_before = drones
        for _ in range(MAX_TRADE_ASSISTS):
            if drones == 0:
                break
            hits = find_all(bgr, self.det.templates["drone_assist"], DRONE_ROW, SEEN_THRESHOLD)
            if not hits:
                break  # every order slot is filled (or nothing is being acquired)
            self.tap_expect("drone_assist", ["drone_dialog"], "trade_orders", xy=(hits[0][1], hits[0][2]))
            self.drone_dialog_max()
            _, bgr = self.wait_seen(["trade_orders"], 10)
            self.sleep(1.0)
            bgr = self.frame()
            after = self.read_drones(bgr)
            self.result.trade_assists += 1
            if after is not None and drones is not None and after >= drones:
                break  # nothing was used
            drones = after
        self.result.drones_after = drones
        self.back_to_base()

    def drones_factory(self, tile: tuple[int, int], n_factories: int) -> None:
        self.tap("tile_factory", tile)
        self.sleep(2.5)
        self.tap("room_panel_factory")
        _, bgr = self.wait_seen(["factory_detail"], 10)
        self.result.drones_before = self.read_drones(bgr)
        for i in range(n_factories):
            self.tap(f"factory_{i + 1}", (FACTORY_LIST_X, int(FACTORY_LIST_Y0 + i * FACTORY_LIST_DY)))
            self.sleep(1.5)
            bgr = self.frame()
            if self.seen(bgr, "gold_product"):
                self.tap_expect("factory_drone", ["drone_dialog"], "factory_detail")
                self.drone_dialog_max()
                _, bgr = self.wait_seen(["factory_detail"], 10)
                self.result.factory_assisted = True
                self.result.drones_after = self.read_drones(bgr)
                break
        else:
            self.result.notes.append("no factory is producing 赤金")
        self.back_to_base()

    def open_clue_board(self) -> None:
        self.tap("room_panel_clue")
        self.wait_seen(["clue_board"], 10)
        # When a 线索交流 has just ended, a "本次线索交流活动" summary (visitors / credit) opens
        # over the board a moment later; tapping outside it does nothing, ＜ closes it.
        name, _ = self.wait_seen(["clue_result"], 2.5, optional=True)
        if name:
            self.tap("back")
            self.wait_seen(["clue_board"], 10)

    def clues(self, tile: tuple[int, int]) -> None:
        """Send duplicates (frees room) -> receive -> daily -> fill the board and unlock (线索交流)
        -> send held clues down to CLUE_KEEP. The manual sends come after the board is filled
        so a clue the board still needs is not sent to a friend."""
        self.tap("tile_reception", tile)
        self.sleep(2.5)
        self.open_clue_board()
        self.give_clues(manual=False)
        # receive
        name, _ = self.tap_expect("clue_receive_open", ["clue_receive"], "clue_board", optional=True)
        if name:
            self.tap("clue_receive_all")
            self.result.clues_received = True
            self.sleep(2.0)
            self.tap("back")
            self.sleep(2.0)
            self.open_clue_board()
        # daily
        _, bgr = self.tap_expect("clue_daily_open", ["clue_daily"], "clue_board")
        if blue_ratio(bgr, CLUE_DAILY_BUTTON) > 0.4:
            self.tap("clue_daily_claim")
            self.sleep(2.0)
            self.result.daily_clue = "claimed"
        else:
            self.result.daily_clue = "nothing_to_claim"
            self.tap("clue_daily_close")
            self.sleep(1.0)
        _, bgr = self.wait_seen(["clue_board"], 8)
        self.place_and_unlock(bgr)
        self.give_clues(manual=True)

    def place_and_unlock(self, bgr: np.ndarray) -> None:
        if orange_ratio(bgr, CLUE_QUICK_PLACE_BUTTON) > 0.4:
            self.tap("clue_quick_place")
            self.result.clues_placed = True
            self.sleep(2.5)
            bgr = self.frame()
        if orange_ratio(bgr, CLUE_UNLOCK_BUTTON) > CLUE_EXCHANGE_ORANGE:
            self.result.clue_exchange = "running"
            return
        if mean_brightness(bgr, CLUE_UNLOCK_BUTTON) < CLUE_UNLOCK_BRIGHT:
            self.result.clue_exchange = "not_ready"
            return
        self.tap("clue_unlock")
        _, bgr = self.wait_seen(["clue_exchange"], 10)
        self.result.clue_exchange = "started"
        self.sleep(1.0)
        self.open_clue_board()

    def give_clues(self, manual: bool) -> None:
        """manual=False: only 快捷传递重复线索 (duplicates). manual=True: send the first held
        clue until at most CLUE_KEEP are left."""
        self.tap_expect("clue_give_open", ["clue_give"], "clue_board")
        self.sleep(1.0)
        count = self.read_clue_count(self.frame())
        for _ in range(0 if manual else 5):
            self.tap("clue_quick_send")
            self.sleep(2.5)
            new = self.read_clue_count(self.frame())
            if new is None or count is None or new >= count:
                break
            self.result.clues_quick_sent += count - new
            count = new
        sends = 0
        while manual and count is not None and count > CLUE_KEEP and sends < MAX_MANUAL_CLUE_SENDS:
            self.tap("clue_first_held")
            self.sleep(1.0)
            self.tap("friend_send", (1500, FRIEND_SEND_Y[sends % len(FRIEND_SEND_Y)]))
            self.sleep(2.5)
            sends += 1
            new = self.read_clue_count(self.frame())
            if new is None or new >= count:
                break
            self.result.clues_manual_sent += count - new
            count = new
        self.result.clue_count_end = count
        self.tap_expect("clue_give_close", ["clue_board"], "clue_give")

    def leave(self) -> None:
        self.tap("nav_home_button")
        self.wait_seen(["quicknav"], 10)
        self.tap("nav_home_item")
        name, _ = self.wait_seen(["leave_base", "home"], 15)
        if name == "leave_base":
            self.tap("leave_confirm")
            self.wait_seen(["home"], 30)

    def run(self, drones: bool = True, clues: bool = True, shift: bool = True, leave: bool = True) -> BaseResult:
        r = self.result
        try:
            if drones:
                scr, _ = self.wait_seen(["home", "base"], 10)
                if scr == "home":
                    r.gold = self.read_gold()
                    r.drone_target = drone_target(r.gold)
                else:
                    r.notes.append("started inside the base: 赤金 not read, drones skipped")
            self.enter_base()
            self.do_bar(shift)
            if r.drone_target or clues:
                tiles = self.overview()
                if r.drone_target == "trade":
                    if tiles["tile_trade"]:
                        self.drones_trade(tiles["tile_trade"][0][1:])
                    else:
                        r.notes.append("trade post tile not found")
                elif r.drone_target == "factory":
                    if tiles["tile_factory"]:
                        self.drones_factory(tiles["tile_factory"][0][1:], len(tiles["tile_factory"]))
                    else:
                        r.notes.append("factory tile not found")
                if r.drones_after is not None and r.drones_before != r.drones_after:
                    self.sleep(1.5)
                    self.do_bar(shift, after_drones=True)
                if clues:
                    if r.drone_target:
                        tiles = self.overview()
                    if tiles["tile_reception"]:
                        self.clues(tiles["tile_reception"][0][1:])
                    else:
                        r.notes.append("reception tile not found")
            if shift and "fatigue" in r.pointers_left:
                r.status = "needs_attention"
                r.reason = "干员疲劳 remains after checking the shift queue"
            if leave:
                self.leave()
            if "mastery" in r.pointers_left:
                r.notes.append("专精训练 is waiting (not handled here)")
        except NeedsAttention as e:
            r.status, r.reason = "needs_attention", str(e)
        return r


# ----------------------------------------------------------------------------- CLI


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--profile", default="knowledge/profiles/mumu-cn.json")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("read-gold", help="Read 赤金 from the warehouse (start on the home screen)")
    p.add_argument("--skip-drones", action="store_true")
    p.add_argument("--skip-clues", action="store_true")
    p.add_argument("--skip-shift", action="store_true", help="Do not press 队列轮换 / 干员休整")
    p.add_argument("--stay", action="store_true", help="Stay in the base at the end")
    p.add_argument("--save-dir", default=None)
    args = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from ak_backend import open_backend

    save_dir = Path(args.save_dir) if args.save_dir else Path("tmp") / "daily_base" / time.strftime("%Y%m%d_%H%M%S")
    try:
        with open_backend(load_cfg(args.profile)) as be:
            runner = DailyBase(be, WinOcr(), ScreenDetector(), save_dir=save_dir)
            if args.cmd == "read-gold":
                print(json.dumps({"gold": runner.read_gold(), "log": runner.log}, ensure_ascii=False))
                sys.exit(0)
            res = runner.run(drones=not args.skip_drones, clues=not args.skip_clues, shift=not args.skip_shift, leave=not args.stay)
        out = dict(res.__dict__)
        out["log"] = runner.log
        print(json.dumps(out, ensure_ascii=False, indent=1))
        code = 0 if res.status == "ok" else 2
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"status": "error", "reason": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        code = 1
    sys.exit(code)


if __name__ == "__main__":
    main()
