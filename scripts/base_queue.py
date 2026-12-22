"""Base shift queues (进驻总览 → 编辑队列) on the MuMu CN client (1600x900).

Writes the preset queues (队列1 / 队列2) of each room from a plan, picks operators
in the queue picker by name, puts queue 1 on duty in every room, and checks the
queue count of every room.

How a name is found in the picker:
1. Clear the selection, then for each class of the wanted names open the
   职业 filter (top right) and pick that class: one class is 2-3 screens
   instead of 30+ for the whole roster.
2. OCR the name bar of every card and match it against operators of that
   class only (scripts/data/cn_operator_class.json), so short names
   (芬, 遥, 卡缇) are not confused with the rest of the roster.
3. After each tap, read the big name in the left panel (or the blue frame of
   the card when the panel OCR is empty). A wrong tap is tapped again to undo.
4. Resting / working operators are sorted to the end of the list: a last look
   is taken at the end of the class list. There, a card whose name bar does not
   read (Windows OCR misses some names now and then) is tapped and checked by
   the panel name. If a name is still missing, every page is probed that way.
The class filter is reset to ALL before returning.

Start screens:
  pick / set-queue: the picker is open (set-queue: the queue editor is open)
  apply / activate-q1 / check: the queue editor (编辑队列) is open, any room

Usage:
  python scripts/base_queue.py pick 德克萨斯 拉普兰德 冻河 [--confirm]
  python scripts/base_queue.py set-queue 1 德克萨斯 拉普兰德 冻河
  python scripts/base_queue.py apply plan.json [--only trade,gold]
  python scripts/base_queue.py activate-q1
  python scripts/base_queue.py check

plan.json: {"shifts": [{"trade": [...], "gold": [...], ...}, {...}],
            "room_numbers": {"ctrl": 1, "meet": 2, ...}}   # 房间N/13 of each room id
"room_numbers" may be left out for the 153 layout of DEFAULT_ROOM_NUMBERS.

Safety: only taps in the queue editor and the picker. No queue is deleted
(rooms with 3 queues are reported by `check`). `apply` confirms a picker only
when every wanted name was selected and verified; otherwise it stops with
exit code 2 and leaves the picker open for a hand pick.

Exit codes: 0 done, 1 error, 2 needs attention.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Sequence

import cv2
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from cv_files import write_image
from daily_farm import REF_H, REF_W, Ocr, WinOcr, load_cfg, to_ref_bgr  # noqa: E402

CLASS_TABLE_PATH = SCRIPTS_DIR / "data" / "cn_operator_class.json"

# Tap targets (px, 1600x900). Verified 2026-12-09.
TAP = {
    "clear": (633, 845),  # 清空选择
    "confirm": (1475, 845),  # 确认 (bar closed)
    "back": (55, 47),
    "class_open": (1555, 50),  # 职业
    "class_close": (1570, 47),  # 收起
    "prev_room": (172, 417),
    "next_room": (1428, 417),
    "q1_row": (640, 517),
    "q2_row": (640, 717),
    "q1_swap": (1304, 520),  # ⇌ of 队列1: put queue 1 on duty now
    "swap_confirm": (1200, 852),  # 确认进行本次排班调整？
}
CLASS_Y = {"ALL": 113, "PIONEER": 175, "WARRIOR": 275, "TANK": 370, "SNIPER": 463,
           "CASTER": 550, "MEDIC": 650, "SUPPORT": 750, "SPECIAL": 842}
CLASS_X = 1550

# Picker cards
CARD_W = 172
NAME_ROWS = ((402, 437), (753, 788))  # name bar y of the top / bottom row
SEL_Y = (96, 794)  # blue frame edge: top edge (top row), bottom edge (bottom row; its top touches the frame above)
TAP_Y = (250, 580)
ANCHOR_BAND = (380, 400)  # dark mark under each top-row card
LIST_X0 = 498
PANEL_NAME_BOX = (25, 180, 330, 248)  # big name of the last tapped operator
CONFIRM_PX = (1475, 845)  # blue when the picker is open and the class bar is closed
BAR_OPEN_PX = (1300, 845)  # 确认 moves left (blue here) while the class bar is open

# Queue editor
ROOM_NO_BOX = (1180, 60, 1340, 110)  # 房间N/13
QUEUE_COUNT_BOX = (320, 370, 700, 420)  # 预设队列 (N/3)
Q1_SWAP_BOX = (1285, 480, 1325, 560)

# Room numbers (房间N/13) of the 153 base this was verified on. Other bases differ.
DEFAULT_ROOM_NUMBERS = {"ctrl": 1, "meet": 2, "rec1": 3, "gold": 4, "rec2": 5, "rec3": 6, "rec4": 7,
                        "trade": 8, "pow1": 9, "pow2": 10, "pow3": 11, "office": 12}

TAP_WAIT = 1.4  # the picker updates the left panel ~1 s after a tap
STRIP = r"[\s·•・\-丨|，,、。.:：《》「」\[\]【】'\"`]"


# ----------------------------------------------------------------------------- pure helpers


def clean(text: str) -> str:
    return re.sub(STRIP, "", text or "")


def best_name(text: str, pool: Sequence[str], targets: Sequence[str] = ()) -> tuple[str | None, float]:
    """Match OCR text to a name of `pool`: (name, score). Score 0.0 means ambiguous.

    With a small pool (one class), a unique first character is enough (0.6); if
    the first character is shared, a unique match among `targets` is taken (0.55).
    The caller verifies every tap, so a wrong guess is undone.
    """
    t = clean(text)
    if not t or not pool:
        return None, 0.0
    if t in pool:
        return t, 1.0
    firsts = [n for n in pool if clean(n)[:1] == t[0]]
    if len(firsts) == 1:
        return firsts[0], 0.6
    tf = [n for n in firsts if n in targets]
    if len(tf) == 1:
        return tf[0], 0.55
    sc = sorted(((difflib.SequenceMatcher(None, clean(n), t).ratio(), n) for n in pool), reverse=True)
    if len(sc) > 1 and sc[0][0] - sc[1][0] < 0.05:
        return sc[0][1], 0.0
    return sc[0][1], sc[0][0]


def same_name(read: str, name: str) -> bool:
    r = clean(read)
    return bool(r) and (r == clean(name) or difflib.SequenceMatcher(None, r, clean(name)).ratio() >= 0.5)


@dataclass
class Card:
    col: int
    row: int
    left: int

    @property
    def tap(self) -> tuple[int, int]:
        return (self.left + CARD_W // 2, TAP_Y[self.row])


def find_cards(bgr: np.ndarray) -> list[Card]:
    """Fully visible cards, from the dark mark under each top-row card."""
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    dark = (g[ANCHOR_BAND[0]:ANCHOR_BAND[1], :] < 90).mean(0) > 0.8
    lefts, start = [], None
    for x in range(470, REF_W):
        if dark[x] and start is None:
            start = x
        if not dark[x] and start is not None:
            if 6 <= x - start <= 30:
                lefts.append(start - 16)
            start = None
    return [Card(k, r, L) for k, L in enumerate(lefts) if L >= LIST_X0 and L + CARD_W <= REF_W for r in (0, 1)]


def is_selected(bgr: np.ndarray, card: Card) -> bool:
    y = SEL_Y[card.row]
    b, _, r = bgr[y - 3:y + 3, card.left + 20:card.left + 60].reshape(-1, 3).mean(0)
    return bool(b > 170 and r < 120)


def is_blue(px: Sequence[float], min_b: float = 150) -> bool:
    return bool(px[0] > min_b and px[2] < 60)


def picker_open(bgr: np.ndarray) -> bool:
    x, y = CONFIRM_PX
    return is_blue(bgr[y, x])


def class_bar_open(bgr: np.ndarray) -> bool:
    x, y = BAR_OPEN_PX
    return is_blue(bgr[y, x])


def q1_swap_enabled(bgr: np.ndarray) -> bool:
    """⇌ of queue 1 is blue (can be pressed); grey when that queue is on duty or blocked."""
    x0, y0, x1, y1 = Q1_SWAP_BOX
    b, _, r = bgr[y0:y1, x0:x1].reshape(-1, 3).mean(0)
    return bool(b > r + 50)


def parse_room_no(text: str) -> int | None:
    t = (text or "").translate(str.maketrans({"l": "1", "I": "1", "|": "1", "O": "0", "o": "0"}))
    m = re.search(r"(\d+)\s*/\s*1\s*3", t)
    return int(m.group(1)) if m else None


def parse_queue_count(text: str) -> int | None:
    m = re.search(r"(\d)\s*/\s*3", text or "")
    return int(m.group(1)) if m else None


def group_by_class(names: Sequence[str], table: dict[str, str]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for n in names:
        groups.setdefault(table.get(n, "ALL"), []).append(n)
    return groups


def page_shift(a: np.ndarray, b: np.ndarray) -> int:
    """How far the card list moved left between two screenshots (px)."""
    ga = cv2.cvtColor(a[100:800, 500:1590], cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(b[100:800, 500:1590], cv2.COLOR_BGR2GRAY)
    res = cv2.matchTemplate(ga, gb[:, :300], cv2.TM_CCOEFF_NORMED)
    return int(cv2.minMaxLoc(res)[3][0])


def name_crops(bgr: np.ndarray, card: Card) -> list[np.ndarray]:
    """Two crops of a name bar for OCR: tight dark-on-white text, and the wide plain bar."""
    y0, y1 = NAME_ROWS[card.row]
    out = []
    g = cv2.cvtColor(bgr[y0 - 2:y1 + 2, card.left + 20:card.left + CARD_W - 8], cv2.COLOR_BGR2GRAY)
    ys, xs = np.where(g > 200)
    if len(xs) >= 15:
        t = 255 - g[max(0, ys.min() - 4):ys.max() + 5, max(0, xs.min() - 4):xs.max() + 5]
        t = cv2.resize(t, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        out.append(cv2.copyMakeBorder(t, 25, 25, 40, 40, cv2.BORDER_CONSTANT, value=255))
    else:
        out.append(np.full((60, 120), 255, np.uint8))
    w = cv2.resize(bgr[y0:y1, card.left + 30:card.left + CARD_W - 6], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    w = cv2.bitwise_not(cv2.cvtColor(w, cv2.COLOR_BGR2GRAY))
    out.append(cv2.copyMakeBorder(w, 20, 20, 20, 20, cv2.BORDER_REPLICATE))
    return out


def stack_sheet(crops: Sequence[np.ndarray], gap: int = 0) -> tuple[np.ndarray, list[tuple[int, int]]]:
    """Stack grey crops into one white sheet; returns the sheet and the y span of each crop."""
    w = max(c.shape[1] for c in crops) + 80
    rows, spans, y = [], [], 0
    for c in crops:
        h = c.shape[0]
        pad = np.full((h + gap, w), 255, np.uint8)
        pad[gap // 2:gap // 2 + h, 40:40 + c.shape[1]] = c
        rows.append(pad)
        spans.append((y + gap // 2, y + gap // 2 + h))
        y += h + gap
    return np.vstack(rows), spans


def assign_lines(lines: Sequence[tuple[int, int, str]], spans: Sequence[tuple[int, int]]) -> list[str]:
    """Give each OCR line (top, bottom, text) to the crop whose span holds its middle."""
    out = [""] * len(spans)
    for top, bottom, text in lines:
        cy = (top + bottom) / 2
        for i, (a, b) in enumerate(spans):
            if a - 10 <= cy <= b + 10:
                out[i] += text
                break
    return out


PREFIX_FONT = Path("C:/Windows/Fonts/msyh.ttc")
# (word, gap as a share of the text height, binarize). Each of these read 芬 and 宴, which
# Windows OCR returns nothing for when they stand alone; no single one reads every name.
PREFIXES = (("名称：", 0.3, False), ("干员", 0.8, False), ("代号", 0.5, True))
_word_cache: dict[tuple[str, int], np.ndarray] = {}


def _word(word: str, h: int) -> np.ndarray:
    if (word, h) not in _word_cache:
        from PIL import Image, ImageDraw, ImageFont

        font = ImageFont.truetype(str(PREFIX_FONT), max(8, int(h * 0.85)))
        im = Image.new("L", (int(h * len(word) * 1.1) + 10, h), 255)
        ImageDraw.Draw(im).text((0, 0), word, font=font, fill=0)
        _word_cache[(word, h)] = np.array(im)
    return _word_cache[(word, h)]


def with_prefix(gray: np.ndarray, variant: tuple[str, float, bool] = PREFIXES[0]) -> np.ndarray:
    """Put a rendered word before dark text on a light crop, so a short name is read as part of a line."""
    word, gap, binarize = variant
    ys, xs = np.where(gray < 128)
    if len(xs) < 10 or not PREFIX_FONT.exists():
        return gray
    t = gray[max(0, ys.min() - 4):ys.max() + 5, max(0, xs.min() - 4):xs.max() + 5]
    h = t.shape[0]
    row = np.hstack([_word(word, h), np.full((h, max(4, int(h * gap))), 255, np.uint8), t])
    if binarize:
        row = np.where(row < 140, 0, 255).astype(np.uint8)
    row = cv2.resize(row, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    return cv2.copyMakeBorder(row, 40, 40, 80, 80, cv2.BORDER_CONSTANT, value=255)


def strip_prefix(text: str) -> str:
    t = clean(text)
    for word, _, _ in PREFIXES:
        w = clean(word)
        for k in range(len(w), 0, -1):  # the whole word, or its tail when the first character was dropped
            if t.startswith(w[-k:]):
                return t[k:]
    return t


def majority(texts: Sequence[str]) -> str:
    """Most common non-empty text (ties: the first one)."""
    xs = [t for t in texts if t]
    return max(xs, key=xs.count) if xs else ""


def box_crop(bgr: np.ndarray, box: tuple[int, int, int, int], scale: int = 3) -> np.ndarray:
    x0, y0, x1, y1 = box
    c = cv2.resize(bgr[y0:y1, x0:x1], None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return cv2.copyMakeBorder(c, 20, 20, 20, 20, cv2.BORDER_REPLICATE)


def load_class_table(path: Path = CLASS_TABLE_PATH) -> dict[str, str]:
    return json.loads(path.read_text(encoding="utf-8"))


# ----------------------------------------------------------------------------- picker


class LineOcr(WinOcr):
    """WinOcr that can also return each recognised line with its y position (win_ocr.ps1 -Lines)."""

    def read_lines(self, image: np.ndarray) -> list[tuple[int, int, str]]:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "sheet.png"
            write_image(path, image)
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.script), "-Lines"]
                + (["-Lang", self.lang] if self.lang else []),
                input=str(path.resolve()), capture_output=True, text=True, encoding="utf-8", timeout=self.timeout_s)
        out = []
        for line in proc.stdout.splitlines():
            parts = line.split("	", 3)
            if len(parts) == 4 and parts[1].lstrip("-").isdigit() and parts[2].lstrip("-").isdigit():
                out.append((int(parts[1]), int(parts[2]), parts[3].strip()))
        return out


class NeedsAttention(Exception):
    pass


@dataclass
class PickResult:
    found: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    taps: list[dict[str, Any]] = field(default_factory=list)


class QueuePicker:
    def __init__(self, be: Any, ocr: Ocr, table: dict[str, str], log: Callable[[str], None] | None = None,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self.be = be
        self.ocr = ocr
        self.table = table
        self.log = log or (lambda m: None)
        self.sleep = sleep

    # -- device
    def grab(self) -> np.ndarray:
        return to_ref_bgr(self.be.capture_full())

    def tap(self, xy: tuple[int, int], wait: float = 1.0) -> None:
        self.be.click_rel(xy[0] / REF_W, xy[1] / REF_H, force=True)
        self.sleep(wait)

    def drag(self, x0: int, x1: int, ms: int, hold: int = 0) -> None:
        kw = {"end_hold_ms": hold} if hold else {}
        self.be.drag_rel(x0 / REF_W, 560 / REF_H, x1 / REF_W, 560 / REF_H, duration_ms=ms, force=True, **kw)

    # -- screen parts
    def panel_name(self, bgr: np.ndarray) -> str:
        x0, y0, _, y1 = PANEL_NAME_BOX
        name_only = cv2.cvtColor(bgr[y0:y1, x0:215], cv2.COLOR_BGR2GRAY)  # left of the morale bar
        texts = self.ocr.read([with_prefix(name_only, v) for v in PREFIXES] + [box_crop(bgr, PANEL_NAME_BOX, 2)])
        return majority([strip_prefix(t) for t in texts[:-1]]) or clean(texts[-1])

    def read_page(self, bgr: np.ndarray, pool: Sequence[str], targets: Sequence[str]) -> list[dict[str, Any]]:
        """Name of every visible card, best of four reads: the tight crops stacked on one sheet,
        the tight and wide crops one by one, and the tight crop after a rendered "干员"
        (Windows OCR finds some names only one of these ways)."""
        cards = find_cards(bgr)
        crops = [name_crops(bgr, card) for card in cards]
        n = len(crops)
        single = self.ocr.read([c[0] for c in crops] + [c[1] for c in crops]
                               + [with_prefix(c[0]) for c in crops]) if crops else []
        sheet = [""] * n
        if hasattr(self.ocr, "read_lines") and crops:
            img, spans = stack_sheet([c[0] for c in crops])
            sheet = assign_lines(self.ocr.read_lines(img), spans)
        out = []
        for i, card in enumerate(cards):
            texts = (sheet[i], single[i], single[n + i], strip_prefix(single[2 * n + i]))
            cands = [best_name(t, pool, targets) + (t,) for t in texts]
            name, score, raw = max(cands, key=lambda c: c[1])
            out.append({"card": card, "name": name, "score": score, "ocr": raw, "selected": is_selected(bgr, card)})
        return out

    # -- navigation
    def to_start(self) -> None:
        prev = self.grab()
        for _ in range(60):
            self.drag(520, 1590, 120)
            self.sleep(0.35)
            cur = self.grab()
            if np.abs(cur[100:800, 500:1590].astype(int) - prev[100:800, 500:1590].astype(int)).mean() < 1.0:
                break
            prev = cur
        self.sleep(0.6)

    def to_end(self) -> None:
        for _ in range(5):
            self.drag(1400, 500, 150)
            self.sleep(0.3)
        self.sleep(2.0)

    def set_class(self, cls: str) -> None:
        """Open 职业, pick a class, close the bar. The first tap after the picker opens is often lost."""
        for _ in range(4):
            if class_bar_open(self.grab()):
                break
            self.tap(TAP["class_open"], 1.5)
        else:
            raise NeedsAttention("the class bar (职业) did not open")
        self.tap((CLASS_X, CLASS_Y[cls]), 1.5)
        for _ in range(4):
            if not class_bar_open(self.grab()):
                break
            self.tap(TAP["class_close"], 1.5)
        else:
            raise NeedsAttention("the class bar (职业) did not close")
        self.log(f"class {cls}")

    # -- picking
    def try_card(self, entry: dict[str, Any], res: PickResult) -> bool:
        card: Card = entry["card"]
        self.tap(card.tap, TAP_WAIT)
        after = self.grab()
        panel = self.panel_name(after)
        ok = same_name(panel, entry["name"]) if panel else is_selected(after, card)
        res.taps.append({"name": entry["name"], "ocr": entry["ocr"], "panel": panel, "ok": ok})
        self.log(f"tap {entry['name']} ocr={entry['ocr']} panel={panel} ok={ok}")
        if not ok:
            self.tap(card.tap, TAP_WAIT)  # undo
        return ok

    def scan_class(self, remaining: list[str], pool: Sequence[str], res: PickResult, max_pages: int = 20,
                   probe: bool = False) -> None:
        """Page through the class list and tap the wanted names; with probe, also tap-check unread cards."""
        self.to_start()
        img = self.grab()
        for _ in range(max_pages):
            tapped = False
            page = self.read_page(img, pool, remaining)
            for e in page:
                if e["name"] in remaining and e["score"] >= 0.5 and not e["selected"]:
                    if self.try_card(e, res):
                        remaining.remove(e["name"])
                        res.found.append(e["name"])
                        tapped = True
            if probe and remaining:
                before = len(res.taps)
                self.probe_unread(page, remaining, res)
                tapped = tapped or len(res.taps) > before
            if not remaining:
                return
            if tapped:
                img = self.grab()
            self.drag(1450, 650, 1400, hold=350)
            self.sleep(0.6)
            cur = self.grab()
            if page_shift(img, cur) < 5:
                return
            img = cur

    def probe_unread(self, page: list[dict[str, Any]], remaining: list[str], res: PickResult) -> None:
        """Tap each card whose name bar did not read and check the big name in the left panel."""
        for e in page:
            if not remaining:
                return
            if e["selected"] or (e["name"] and e["score"] >= 0.5):
                continue
            card: Card = e["card"]
            self.tap(card.tap, TAP_WAIT)
            panel = self.panel_name(self.grab())
            hit = next((n for n in remaining if same_name(panel, n)), None)
            res.taps.append({"name": hit, "ocr": e["ocr"], "panel": panel, "ok": bool(hit), "probe": True})
            self.log(f"probe ocr={e['ocr']} panel={panel} hit={hit}")
            if hit:
                remaining.remove(hit)
                res.found.append(hit)
            else:
                self.tap(card.tap, TAP_WAIT)  # undo

    def end_look(self, remaining: list[str], pool: Sequence[str], res: PickResult) -> None:
        """Resting / working operators sit at the end of the list: read the last page, then probe it."""
        self.to_end()
        img = self.grab()
        page = self.read_page(img, pool, remaining)
        for e in page:
            if e["name"] in remaining and e["score"] >= 0.5 and not e["selected"] and self.try_card(e, res):
                remaining.remove(e["name"])
                res.found.append(e["name"])
        if remaining:
            self.probe_unread(self.read_page(self.grab(), pool, remaining), remaining, res)

    def pick(self, names: Sequence[str], passes: int = 2) -> PickResult:
        if not picker_open(self.grab()):
            raise NeedsAttention("the picker is not open (no blue 确认)")
        self.log("pick " + ",".join(names))
        res = PickResult()
        self.tap(TAP["clear"], 1.0)
        try:
            for cls, group in group_by_class(names, self.table).items():
                self.set_class(cls)
                pool = [n for n, c in self.table.items() if c == cls] if cls != "ALL" else list(self.table)
                remaining = list(group)
                for _ in range(passes):
                    if not remaining:
                        break
                    self.scan_class(remaining, pool, res)
                if remaining:
                    self.end_look(remaining, pool, res)
                if remaining:
                    self.scan_class(remaining, pool, res, probe=True)
                res.missing += remaining
        finally:
            self.set_class("ALL")
        return res

    def confirm(self) -> None:
        if not picker_open(self.grab()):
            raise NeedsAttention("确认 is not where expected")
        self.tap(TAP["confirm"], 2.5)


# ----------------------------------------------------------------------------- queue editor


class QueueEditor:
    def __init__(self, picker: QueuePicker, save_dir: Path | None = None) -> None:
        self.p = picker
        self.save_dir = save_dir

    def shot(self, name: str, bgr: np.ndarray | None = None) -> str | None:
        if not self.save_dir:
            return None
        self.save_dir.mkdir(parents=True, exist_ok=True)
        path = self.save_dir / f"{name}.png"
        write_image(path, self.p.grab() if bgr is None else bgr)
        return str(path)

    def room_no(self, bgr: np.ndarray | None = None) -> int | None:
        bgr = self.p.grab() if bgr is None else bgr
        return parse_room_no(self.p.ocr.read([box_crop(bgr, ROOM_NO_BOX)])[0])

    def queue_count(self, bgr: np.ndarray) -> int | None:
        return parse_queue_count(self.p.ocr.read([box_crop(bgr, QUEUE_COUNT_BOX)])[0])

    def step(self, forward: bool = True) -> int | None:
        """Go to the next / previous room; the arrow tap is sometimes late, so check 房间N changed."""
        before = self.room_no()
        for _ in range(3):
            self.p.tap(TAP["next_room" if forward else "prev_room"], 2.5)
            now = self.room_no()
            if now is not None and now != before:
                return now
        raise NeedsAttention(f"room did not change from {before}")

    def goto(self, n: int, total: int = 13) -> None:
        for _ in range(total + 2):
            cur = self.room_no()
            if cur == n:
                return
            if cur is None:
                raise NeedsAttention("房间N/13 not readable (is the queue editor open?)")
            fwd = (n - cur) % total <= total // 2
            self.step(fwd)
        raise NeedsAttention(f"could not reach room {n}")

    def set_queue(self, q: int, names: Sequence[str], confirm: bool = True) -> dict[str, Any]:
        for _ in range(3):  # a tap right after the previous picker closes is sometimes lost
            self.p.tap(TAP[f"q{q}_row"], 2.5)
            if picker_open(self.p.grab()):
                break
        else:
            return {"queue": q, "want": list(names), "found": [], "missing": list(names), "confirmed": False,
                    "error": "picker did not open"}
        res = self.p.pick(names)
        out = {"queue": q, "want": list(names), "found": res.found, "missing": res.missing, "taps": res.taps}
        if res.missing or not confirm:
            out["confirmed"] = False
            out["screenshot"] = self.shot(f"room_q{q}_missing")
            return out
        self.p.confirm()
        out["confirmed"] = True
        return out

    def apply(self, plan: dict[str, Any], only: Sequence[str] | None = None) -> list[dict[str, Any]]:
        shifts = plan["shifts"]
        numbers = plan.get("room_numbers") or DEFAULT_ROOM_NUMBERS
        rooms = sorted({r for s in shifts for r in s}, key=lambda r: numbers.get(r, 99))
        report = []
        for rid in rooms:
            if only and rid not in only:
                continue
            if rid not in numbers:
                raise NeedsAttention(f"no room number for {rid!r} (add room_numbers to the plan)")
            self.goto(numbers[rid])
            rec: dict[str, Any] = {"room": rid, "room_no": numbers[rid], "queues": []}
            report.append(rec)
            for q, team in enumerate(shifts[:2], start=1):
                if rid not in team:
                    continue
                r = self.set_queue(q, team[rid])
                rec["queues"].append(r)
                if not r["confirmed"]:
                    rec["stop"] = f"queue {q}: missing {r['missing']}"
                    return report
        return report

    def activate_q1(self, total: int = 13, passes: int = 2) -> list[dict[str, Any]]:
        """Press ⇌ of queue 1 in every room where it is blue (confirms the pull-from-another-room dialog)."""
        report = []
        for ps in range(passes):
            for _ in range(total):
                img = self.p.grab()
                n = self.room_no(img)
                state = "on duty"
                if q1_swap_enabled(img):
                    self.p.tap(TAP["q1_swap"], 2.5)
                    if self.room_no() is None:  # 确认进行本次排班调整？
                        self.shot(f"swap_dialog_room{n}")
                        self.p.tap(TAP["swap_confirm"], 2.5)
                    state = "applied" if not q1_swap_enabled(self.p.grab()) else "blocked"
                report.append({"pass": ps, "room_no": n, "q1": state})
                self.step(True)
        return report

    def check(self, total: int = 13) -> list[dict[str, Any]]:
        out = []
        for _ in range(total):
            img = self.p.grab()
            out.append({"room_no": self.room_no(img), "queues": self.queue_count(img),
                        "q1_on_duty": not q1_swap_enabled(img)})
            self.step(True)
        return out


# ----------------------------------------------------------------------------- CLI


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--profile", default="knowledge/profiles/mumu-cn.json")
    p.add_argument("--save-dir", default=None)
    sub = p.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("pick", help="Select names in the open picker")
    sp.add_argument("names", nargs="+")
    sp.add_argument("--confirm", action="store_true")
    sq = sub.add_parser("set-queue", help="Set queue 1 or 2 of the room shown in the queue editor")
    sq.add_argument("queue", type=int, choices=(1, 2))
    sq.add_argument("names", nargs="+")
    sa = sub.add_parser("apply", help="Write queue 1/2 of every room from a plan")
    sa.add_argument("plan")
    sa.add_argument("--only", default="", help="Comma-separated room ids")
    sub.add_parser("activate-q1", help="Put queue 1 on duty in every room")
    sub.add_parser("check", help="Queue count and queue-1 state of every room")
    args = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from ak_backend import open_backend

    save_dir = Path(args.save_dir) if args.save_dir else Path("tmp") / "base_queue" / time.strftime("%Y%m%d_%H%M%S")
    log_lines: list[str] = []

    def log(m: str) -> None:
        log_lines.append(f"{time.time():.3f}\t{m}")

    code = 0
    try:
        with open_backend(load_cfg(args.profile)) as be:
            picker = QueuePicker(be, LineOcr(lang="zh-Hans-CN"), load_class_table(), log=log)
            ed = QueueEditor(picker, save_dir)
            if args.cmd == "pick":
                r = picker.pick(args.names)
                if args.confirm and not r.missing:
                    picker.confirm()
                out: Any = r.__dict__
                code = 2 if r.missing else 0
            elif args.cmd == "set-queue":
                out = ed.set_queue(args.queue, args.names)
                code = 0 if out["confirmed"] else 2
            elif args.cmd == "apply":
                plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
                only = [x for x in args.only.split(",") if x] or None
                out = ed.apply(plan, only)
                code = 2 if any("stop" in r for r in out) else 0
            elif args.cmd == "activate-q1":
                out = ed.activate_q1()
                code = 2 if any(r["q1"] == "blocked" for r in out if r["pass"] == 1) else 0
            else:
                out = ed.check()
                code = 2 if any(r["queues"] != 2 for r in out) else 0
        print(json.dumps({"status": "ok" if code == 0 else "needs_attention", "result": out, "log": log_lines},
                         ensure_ascii=False, indent=1, default=lambda o: o.__dict__))
    except NeedsAttention as e:
        print(json.dumps({"status": "needs_attention", "reason": str(e), "log": log_lines}, ensure_ascii=False))
        code = 2
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"status": "error", "reason": f"{type(e).__name__}: {e}", "log": log_lines}, ensure_ascii=False))
        code = 1
    sys.exit(code)


if __name__ == "__main__":
    main()
