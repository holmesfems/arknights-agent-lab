"""Daily sanity farm via 代理指挥 / 代理指挥+ (MuMu CN client, 1600x900).

Goes to the last stage ("前往上一次作战"), sets the 代理指挥 repeat count to
floor(sanity / cost per run) (max 10 per sortie), sorties, waits for the result,
and repeats until sanity runs out. ×N (N >= 2) plays the stage once and counts it
as N runs, so a full sanity bar is usually one battle.

Safety (see README "研究スタンスと運用上の安全ルール"):
- 开始行动 is pressed only when the OCR'd cost "-N" equals count x cost-per-run AND
  is <= the OCR'd sanity. Anything unreadable -> stop without pressing.
- Any screen that is not part of the known flow (e.g. the sanity-restore dialog
  that offers 理性剤 / 源石) -> stop, save a screenshot, exit code 2. Nothing is
  tapped on unknown screens.

Usage:
  python scripts/daily_farm.py --profile knowledge/profiles/mumu-cn.json --dry-run
  python scripts/daily_farm.py --profile knowledge/profiles/mumu-cn.json --max-runs 20
  python scripts/daily_farm.py detect --image tmp/shot.png      # offline screen check

Exit codes: 0 done, 1 error, 2 needs attention (unknown screen / guard refused).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Protocol, Sequence

import cv2
import numpy as np

from cv_files import read_image, write_image

SCRIPTS_DIR = Path(__file__).resolve().parent
REF_W, REF_H = 1600, 900
TEMPLATE_DIR = SCRIPTS_DIR / "templates" / "mumu-cn-1600x900"
OCR_SCRIPT = SCRIPTS_DIR / "win_ocr.ps1"

MAX_PER_SORTIE = 10
MATCH_THRESHOLD = 0.85
# Popups over the home screen still show the icon row (sign-in dialog scored 0.80).
THRESHOLD_OVERRIDE = {"home": 0.92}
# TM_CCOEFF_NORMED ignores brightness; dimmed transition frames would match.
MIN_BRIGHTNESS_RATIO = 0.8
MATCH_MARGIN = 40
# 开始行动 taps the game swallows now and then (2026-12-09: the squad screen just stayed).
# Retry only while the same screen is still showing, after long enough that a slow
# "正在提交反馈至神经…" submit would have moved on.
START_TAPS = 3
STAGE_START_WAIT_S = 10.0
SQUAD_START_WAIT_S = 10.0

# Tap targets (px in the 1600x900 reference frame). Verified 2026-12-07.
TAP = {
    "home_sanity_panel": (1100, 240),
    "terminal_last_battle": (1390, 735),
    "stage_count": (1245, 740),
    "stage_auto_toggle": (1430, 740),
    "stage_start": (1430, 820),
    "wheel_close": (1450, 300),  # description text; harmless when the wheel is closed
    "squad_start": (1378, 630),
    "result_continue": (1300, 800),
    "nav_home_button": (335, 47),
    "nav_home_item": (115, 300),
}
WHEEL_CENTER_Y = 495
WHEEL_ROW_H = 65
WHEEL_X = 1250

# OCR variants per field: (x0, y0, x1, y1), upscale, binarize. Windows OCR misses a
# different value with each crop (e.g. "-42" only read with the icon cut off, "-189"
# only with it), so every field is read several ways and the readings vote.
# The count digit ("×1") is not OCR'd: Windows OCR drops lone glyphs such as "1".
# The count is derived from the cost instead (count = cost / cost per run).
OCR_VARIANTS: dict[str, list[tuple[tuple[int, int, int, int], int, bool]]] = {
    "sanity": [((1400, 20, 1590, 80), 2, False), ((1400, 20, 1590, 80), 2, True)],
    "cost": [
        ((1440, 840, 1545, 885), 3, True),
        ((1440, 840, 1545, 885), 3, False),
        ((1472, 840, 1545, 885), 3, False),
        ((1472, 840, 1545, 885), 3, True),
    ],
}
MIN_VOTES = {"sanity": 1, "cost": 2}
AUTO_BOX_CENTER = (1327, 734, 1339, 746)  # inside the 代理指挥 checkbox
WARN_BANNER_BOX = (620, 780, 1145, 850)  # yellow "检测到当前代理指挥作战存在失误风险"

# Screens checked in priority order (overlays first).
SCREEN_ORDER = ["result", "squad", "battle", "quicknav", "stage", "terminal", "home"]


class NeedsAttention(RuntimeError):
    """Stop without touching the game; a human / LLM should look at the screen."""


# ----------------------------------------------------------------------------- parsing


def parse_sanity(text: str) -> tuple[int, int] | None:
    m = re.search(r"(\d{1,3})\s*/\s*(\d{2,3})", text or "")
    if not m:
        return None
    cur, cap = int(m.group(1)), int(m.group(2))
    if cap < 80 or cap > 999:
        return None
    return cur, cap


def parse_int(text: str) -> int | None:
    m = re.search(r"(\d{1,3})", text or "")
    return int(m.group(1)) if m else None


def plan_count(sanity: int, per_run: int, runs_left: int | None = None) -> int:
    if per_run <= 0:
        return 0
    n = min(MAX_PER_SORTIE, sanity // per_run)
    if runs_left is not None:
        n = min(n, max(0, runs_left))
    return max(0, n)


def wheel_step(current: int, target: int) -> int:
    """Rows to move in one tap (positive = higher count = row above). Max 2 per tap."""
    return max(-2, min(2, target - current))


def wheel_tap_y(step: int) -> int:
    return WHEEL_CENTER_Y - WHEEL_ROW_H * step


@dataclass
class StageNumbers:
    sanity: int | None
    cap: int | None
    cost: int | None

    def count(self, per_run: int) -> int | None:
        if self.cost is None or per_run <= 0 or self.cost % per_run != 0:
            return None
        return self.cost // per_run


def derive_per_run(cost_before: int, cost_after_down: int) -> int | None:
    """Cost per run from the cost before / after moving the wheel one row down.

    Unchanged cost means the wheel was already at x1, so the cost itself is per run.
    """
    if cost_after_down == cost_before:
        return cost_before if cost_before > 0 else None
    diff = cost_before - cost_after_down
    if diff <= 0 or cost_before % diff != 0:
        return None
    return diff


def guard_start(nums: StageNumbers, target: int, per_run: int) -> str | None:
    """Return None if pressing 开始行动 is safe, else the refusal reason."""
    if nums.sanity is None:
        return "sanity unreadable"
    if nums.cost is None:
        return "cost unreadable"
    if target < 1 or per_run < 1:
        return f"bad plan x{target} * {per_run}"
    if nums.cost != target * per_run:
        return f"cost -{nums.cost} != x{target} * {per_run}"
    if nums.cost > nums.sanity:
        return f"cost -{nums.cost} > sanity {nums.sanity}"
    return None


# ----------------------------------------------------------------------------- vision


def to_ref_bgr(frame_rgb: np.ndarray) -> np.ndarray:
    bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
    if bgr.shape[1] != REF_W or bgr.shape[0] != REF_H:
        bgr = cv2.resize(bgr, (REF_W, REF_H), interpolation=cv2.INTER_AREA)
    return bgr


class ScreenDetector:
    def __init__(self, template_dir: Path = TEMPLATE_DIR, threshold: float = MATCH_THRESHOLD) -> None:
        meta = json.loads((template_dir / "templates.json").read_text(encoding="utf-8"))
        self.boxes: dict[str, list[int]] = meta["boxes"]
        # Optional wider search areas for UI that moves (e.g. the base's bell drops below an
        # EMERGENCY banner). Default: the box plus MATCH_MARGIN.
        self.search_area: dict[str, list[int]] = meta.get("search_area", {})
        self.templates = {n: read_image(template_dir / f"{n}.png") for n in self.boxes}
        self.threshold = threshold

    def _match(self, bgr: np.ndarray, name: str) -> tuple[float, tuple[int, int] | None]:
        """(score, centre of the best match in reference px)."""
        tpl = self.templates[name]
        if name in self.search_area:
            sx0, sy0, sx1, sy1 = self.search_area[name]
        else:
            x0, y0, x1, y1 = self.boxes[name]
            sx0, sy0, sx1, sy1 = x0 - MATCH_MARGIN, y0 - MATCH_MARGIN, x1 + MATCH_MARGIN, y1 + MATCH_MARGIN
        sx0, sy0, sx1, sy1 = max(0, sx0), max(0, sy0), min(REF_W, sx1), min(REF_H, sy1)
        region = bgr[sy0:sy1, sx0:sx1]
        if region.shape[0] < tpl.shape[0] or region.shape[1] < tpl.shape[1]:
            return 0.0, None
        res = np.nan_to_num(cv2.matchTemplate(region, tpl, cv2.TM_CCOEFF_NORMED))
        _, best, _, (bx, by) = cv2.minMaxLoc(res)
        th, tw = tpl.shape[:2]
        patch_mean = float(region[by : by + th, bx : bx + tw].mean())
        tpl_mean = float(tpl.mean()) or 1.0
        if patch_mean / tpl_mean < MIN_BRIGHTNESS_RATIO:
            return 0.0, None  # same shapes but dimmed: a transition or an overlay is on top
        return float(best), (sx0 + bx + tw // 2, sy0 + by + th // 2)

    def score(self, bgr: np.ndarray, name: str) -> float:
        return self._match(bgr, name)[0]

    def locate(self, bgr: np.ndarray, name: str) -> tuple[int, int] | None:
        """Centre of `name` in reference px when it is on screen, else None."""
        best, xy = self._match(bgr, name)
        return xy if best >= THRESHOLD_OVERRIDE.get(name, self.threshold) else None

    def scores(self, bgr: np.ndarray) -> dict[str, float]:
        return {n: round(self.score(bgr, n), 3) for n in SCREEN_ORDER if n in self.boxes}

    def classify(self, bgr: np.ndarray) -> str:
        for name in SCREEN_ORDER:
            th = THRESHOLD_OVERRIDE.get(name, self.threshold)
            if name in self.boxes and self.score(bgr, name) >= th:
                return name
        return "unknown"


def auto_toggle_on(bgr: np.ndarray) -> bool:
    """代理指挥 checkbox: filled square = on (centre 255), hollow = off (centre ~30).

    (The ↻ icon of ×2+ pulses, so a template of it is unreliable.)
    """
    x0, y0, x1, y1 = AUTO_BOX_CENTER
    return float(bgr[y0:y1, x0:x1].mean()) > 180


def warn_banner_ratio(bgr: np.ndarray) -> float:
    x0, y0, x1, y1 = WARN_BANNER_BOX
    reg = bgr[y0:y1, x0:x1].astype(int)
    b, g, r = reg[..., 0], reg[..., 1], reg[..., 2]
    yellow = (r > 200) & (g > 170) & (b < 90)
    return float(yellow.mean())


def ocr_crop(bgr: np.ndarray, box: tuple[int, int, int, int], scale: int, binarize: bool) -> np.ndarray:
    x0, y0, x1, y1 = box
    crop = cv2.resize(bgr[y0:y1, x0:x1], None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    if not binarize:
        return crop
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    _, bw = cv2.threshold(gray, 160, 255, cv2.THRESH_BINARY_INV)  # white text -> black on white
    bw = cv2.copyMakeBorder(bw, 30, 30, 60, 60, cv2.BORDER_CONSTANT, value=255)
    return cv2.cvtColor(bw, cv2.COLOR_GRAY2BGR)


def vote(values: Sequence[Any], min_votes: int) -> Any:
    """Most common non-None value if it has >= min_votes and strictly beats any other."""
    counts: dict[Any, int] = {}
    for v in values:
        if v is not None:
            counts[v] = counts.get(v, 0) + 1
    if not counts:
        return None
    ranked = sorted(counts.items(), key=lambda kv: -kv[1])
    top, n = ranked[0]
    if n < min_votes or (len(ranked) > 1 and ranked[1][1] == n):
        return None
    return top


class Ocr(Protocol):
    def read(self, images: Sequence[np.ndarray]) -> list[str]: ...


class WinOcr:
    """Batch OCR through Windows.Media.Ocr (scripts/win_ocr.ps1)."""

    def __init__(self, script: Path = OCR_SCRIPT, timeout_s: float = 30.0, lang: str = "") -> None:
        self.script = script
        self.timeout_s = timeout_s
        self.lang = lang  # "" = user profile languages; e.g. "zh-Hans-CN"

    def read(self, images: Sequence[np.ndarray]) -> list[str]:
        with tempfile.TemporaryDirectory() as td:
            paths = []
            for i, img in enumerate(images):
                p = Path(td) / f"ocr_{i}.png"
                write_image(p, img)
                paths.append(str(p.resolve()))
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.script)]
                + (["-Lang", self.lang] if self.lang else []),
                input="\n".join(paths),
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=self.timeout_s,
            )
        out = [""] * len(images)
        for line in proc.stdout.splitlines():
            idx, _, text = line.partition("\t")
            if idx.strip().isdigit() and int(idx) < len(out):
                out[int(idx)] = text.strip()
        return out


def read_stage_numbers(bgr: np.ndarray, ocr: Ocr) -> StageNumbers:
    keys, imgs = [], []
    for key, variants in OCR_VARIANTS.items():
        for box, scale, binarize in variants:
            keys.append(key)
            imgs.append(ocr_crop(bgr, box, scale, binarize))
    texts = ocr.read(imgs)
    san = vote([parse_sanity(t) for k, t in zip(keys, texts) if k == "sanity"], MIN_VOTES["sanity"])
    cost = vote([parse_int(t) for k, t in zip(keys, texts) if k == "cost"], MIN_VOTES["cost"])
    return StageNumbers(sanity=san[0] if san else None, cap=san[1] if san else None, cost=cost)


# ----------------------------------------------------------------------------- runner


@dataclass
class FarmResult:
    status: str = "ok"
    reason: str = ""
    runs: int = 0
    sorties: list[dict[str, Any]] = field(default_factory=list)
    sanity_start: int | None = None
    sanity_end: int | None = None
    per_run: int | None = None
    screenshots: list[str] = field(default_factory=list)


class DailyFarm:
    def __init__(
        self,
        be: Any,
        ocr: Ocr,
        detector: ScreenDetector,
        save_dir: Path | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        poll_s: float = 0.7,
        battle_timeout_s: float = 600.0,
        banner_limit_s: float = 45.0,
    ) -> None:
        self.be = be
        self.ocr = ocr
        self.det = detector
        self.save_dir = save_dir
        self.sleep = sleep
        self.clock = clock
        self.poll_s = poll_s
        self.battle_timeout_s = battle_timeout_s
        self.banner_limit_s = banner_limit_s
        self.result = FarmResult()
        self.log: list[str] = []

    # -- primitives
    def tap(self, key: str, xy: tuple[int, int] | None = None) -> None:
        x, y = xy if xy is not None else TAP[key]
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

    def wait_for(self, wanted: set[str], timeout_s: float) -> tuple[str, np.ndarray]:
        """Poll until one of `wanted` screens shows (transitions are 'unknown' for a moment)."""
        t0 = self.clock()
        while True:
            bgr = self.frame()
            scr = self.det.classify(bgr)
            if scr in wanted:
                return scr, bgr
            if self.clock() - t0 > timeout_s:
                self.snapshot(bgr, f"timeout_{scr}")
                raise NeedsAttention(f"waited {timeout_s:.0f}s for {sorted(wanted)}, screen is {scr}")
            self.sleep(self.poll_s)

    # -- navigation
    def goto_stage(self) -> np.ndarray:
        scr, bgr = self.wait_for(set(SCREEN_ORDER), timeout_s=10)
        self.log.append(f"start screen: {scr}")
        if scr == "home":
            self.tap("home_sanity_panel")
            scr, bgr = self.wait_for({"terminal"}, timeout_s=15)
        if scr == "terminal":
            self.tap("terminal_last_battle")
            scr, bgr = self.wait_for({"stage"}, timeout_s=15)
        if scr == "result":
            self.tap("result_continue")
            scr, bgr = self.wait_for({"stage"}, timeout_s=30)
        if scr == "quicknav":
            self.snapshot(bgr, "quicknav")
            raise NeedsAttention("quick-nav menu is open; close it first")
        if scr != "stage":
            self.snapshot(bgr, f"start_{scr}")
            raise NeedsAttention(f"cannot start from screen {scr}")
        return bgr

    def press_stage_start(self) -> None:
        """Tap the stage's 开始行动 and wait for the squad screen. Retried only while the
        stage screen is still showing (anything else, e.g. the sanity-restore dialog,
        stops without another tap). Right after the tap the stage screen is still shown,
        so only "squad" counts as arrival."""
        for i in range(START_TAPS):
            self.tap("stage_start")
            t0 = self.clock()
            while True:
                bgr = self.frame()
                scr = self.det.classify(bgr)
                if scr == "squad":
                    return
                if self.clock() - t0 > STAGE_START_WAIT_S:
                    break
                self.sleep(self.poll_s)
            if scr != "stage":
                self.snapshot(bgr, f"timeout_{scr}")
                raise NeedsAttention(f"squad screen did not appear after 开始行动, screen is {scr}")
            if i + 1 < START_TAPS:
                self.log.append(f"retry stage_start ({i + 1})")
        self.snapshot(bgr, "stage_start_ignored")
        raise NeedsAttention(f"stage 开始行动 did not register after {START_TAPS} taps")

    def go_home(self) -> None:
        self.tap("nav_home_button")
        self.wait_for({"quicknav"}, timeout_s=10)
        self.tap("nav_home_item")
        self.wait_for({"home"}, timeout_s=20)

    # -- stage screen
    def read_numbers(self, tries: int = 3) -> StageNumbers:
        nums = StageNumbers(None, None, None)
        for _ in range(tries):
            bgr = self.frame()
            if self.det.classify(bgr) == "stage":
                nums = read_stage_numbers(bgr, self.ocr)
                if nums.sanity is not None and nums.cost is not None:
                    return nums
            self.sleep(0.8)
        return nums

    def auto_on(self) -> bool:
        return auto_toggle_on(self.frame())

    def ensure_auto_on(self) -> None:
        if self.auto_on():
            return
        # Count field hidden -> 代理指挥 is off (or unavailable). Toggle once and re-check.
        self.tap("stage_auto_toggle")
        self.sleep(1.0)
        if not self.auto_on():
            raise NeedsAttention("代理指挥 count field not visible after toggling (no auto record?)")

    def wheel_move(self, step: int) -> StageNumbers:
        self.tap("stage_count")
        self.sleep(1.0)
        self.tap("wheel_row", (WHEEL_X, wheel_tap_y(step)))
        self.sleep(0.8)
        self.tap("wheel_close")
        self.sleep(0.8)
        return self.read_numbers()

    def probe_per_run(self, nums: StageNumbers) -> tuple[int, StageNumbers]:
        if nums.cost is None:
            raise NeedsAttention("cost unreadable on the stage screen")
        after = self.wheel_move(-1)
        if after.cost is None:
            raise NeedsAttention("cost unreadable after moving the wheel")
        per_run = derive_per_run(nums.cost, after.cost)
        if per_run is None:
            raise NeedsAttention(f"cannot derive cost per run (cost {nums.cost} -> {after.cost})")
        return per_run, after

    def set_count(self, target: int, per_run: int, nums: StageNumbers) -> StageNumbers:
        for _ in range(8):
            cur = nums.count(per_run)
            if cur is None:
                raise NeedsAttention(f"cost -{nums.cost} is not a multiple of {per_run}")
            if cur == target:
                return nums
            nums = self.wheel_move(wheel_step(cur, target))
        raise NeedsAttention(f"could not set count to x{target} (cost now -{nums.cost})")

    # -- one sortie
    def sortie(self, target: int, per_run: int, dry_run: bool) -> bool:
        nums = self.set_count(target, per_run, self.read_numbers())
        refusal = guard_start(nums, target, per_run)
        bgr = self.frame()
        if refusal is None and self.det.classify(bgr) != "stage":
            refusal = "stage screen not clear (wheel or another overlay open)"
        if refusal:
            self.snapshot(bgr, "guard_refused")
            raise NeedsAttention(f"guard refused 开始行动: {refusal}")
        entry: dict[str, Any] = {"count": target, "cost": nums.cost, "sanity_before": nums.sanity}
        if dry_run:
            entry["dry_run"] = True
            self.snapshot(bgr, "dry_run_ready")
            self.result.sorties.append(entry)
            return False

        self.press_stage_start()
        self.tap("squad_start")

        t0 = self.clock()
        last_tap, squad_taps = t0, 1
        banner_since: float | None = None
        while True:
            bgr = self.frame()
            scr = self.det.classify(bgr)
            if scr == "result":
                break
            if scr == "squad" and self.clock() - last_tap > SQUAD_START_WAIT_S:
                if squad_taps >= START_TAPS:
                    self.snapshot(bgr, "squad_start_ignored")
                    raise NeedsAttention(f"squad 开始行动 did not register after {squad_taps} taps")
                self.log.append(f"retry squad_start ({squad_taps})")
                self.tap("squad_start")
                last_tap, squad_taps = self.clock(), squad_taps + 1
            if scr == "battle" and warn_banner_ratio(bgr) > 0.4:
                banner_since = banner_since if banner_since is not None else self.clock()
                if self.clock() - banner_since > self.banner_limit_s:
                    self.snapshot(bgr, "auto_risk_banner")
                    raise NeedsAttention("auto-deploy risk banner persisted; take over manually?")
            else:
                banner_since = None
            if self.clock() - t0 > self.battle_timeout_s:
                self.snapshot(bgr, f"battle_timeout_{scr}")
                raise NeedsAttention("battle did not finish in time")
            self.sleep(2.0)
        self.sleep(2.5)  # let the drop icons animate in
        bgr = self.frame()
        self.snapshot(bgr, f"result_x{target}")
        entry["battle_s"] = round(self.clock() - t0, 1)

        for _ in range(6):
            self.tap("result_continue")
            try:
                self.wait_for({"stage"}, timeout_s=8)
                break
            except NeedsAttention:
                continue
        else:
            raise NeedsAttention("did not return to the stage screen after the result")
        self.result.sorties.append(entry)
        self.result.runs += target
        return True

    def run(self, max_runs: int | None = None, dry_run: bool = False, go_home: bool = True,
            entry: Callable[[], None] | None = None) -> FarmResult:
        """`entry` (e.g. event_farm.EventStage.goto) opens the stage screen instead of 前往上一次作战."""
        try:
            if entry is None:
                self.goto_stage()
            else:
                entry()
                self.wait_for({"stage"}, timeout_s=10)
            self.ensure_auto_on()
            nums = self.read_numbers()
            if nums.sanity is None:
                raise NeedsAttention("sanity unreadable on the stage screen")
            per_run, nums = self.probe_per_run(nums)
            self.result.per_run = per_run
            self.result.sanity_start = nums.sanity
            while True:
                runs_left = None if max_runs is None else max_runs - self.result.runs
                target = plan_count(nums.sanity or 0, per_run, runs_left)
                if target == 0:
                    self.result.reason = "max runs reached" if runs_left == 0 else "sanity below one run"
                    break
                if not self.sortie(target, per_run, dry_run):
                    self.result.reason = "dry run: stopped before 开始行动"
                    break
                nums = self.read_numbers()
                if nums.sanity is None:
                    raise NeedsAttention("sanity unreadable after the sortie")
            self.result.sanity_end = nums.sanity
            if go_home:
                self.go_home()
        except NeedsAttention as e:
            self.result.status = "needs_attention"
            self.result.reason = str(e)
        return self.result


# ----------------------------------------------------------------------------- CLI


def load_cfg(profile: str | None) -> dict[str, Any]:
    if not profile:
        return {"backend": "mumu"}
    return json.loads(Path(profile).read_text(encoding="utf-8"))


def cmd_detect(args: argparse.Namespace) -> int:
    det = ScreenDetector()
    if args.image:
        bgr = read_image(args.image)
        bgr = cv2.resize(bgr, (REF_W, REF_H)) if bgr.shape[:2] != (REF_H, REF_W) else bgr
    else:
        from ak_backend import open_backend

        with open_backend(load_cfg(args.profile)) as be:
            bgr = to_ref_bgr(be.capture_full())
    out: dict[str, Any] = {"screen": det.classify(bgr), "scores": det.scores(bgr)}
    if args.ocr:
        nums = read_stage_numbers(bgr, WinOcr())
        out["numbers"] = nums.__dict__
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    from ak_backend import open_backend

    save_dir = Path(args.save_dir) if args.save_dir else Path("tmp") / "daily_farm" / time.strftime("%Y%m%d_%H%M%S")
    with open_backend(load_cfg(args.profile)) as be:
        farm = DailyFarm(be, WinOcr(), ScreenDetector(), save_dir=save_dir)
        res = farm.run(max_runs=args.max_runs, dry_run=args.dry_run, go_home=not args.no_home)
    out = dict(res.__dict__)
    out["log"] = farm.log
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if res.status == "ok" else 2


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--profile", default="knowledge/profiles/mumu-cn.json")
    sub = p.add_subparsers(dest="cmd")
    pd = sub.add_parser("detect", help="Classify the current screen (or --image) and print template scores")
    pd.add_argument("--image")
    pd.add_argument("--ocr", action="store_true", help="Also OCR sanity / count / cost")
    p.add_argument("--dry-run", action="store_true", help="Navigate and set the count, but never press 开始行动")
    p.add_argument("--max-runs", type=int, default=None, help="Upper limit on runs (sanity units of one stage)")
    p.add_argument("--no-home", action="store_true", help="Stay on the stage screen at the end")
    p.add_argument("--save-dir", default=None)
    args = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # cp932 consoles cannot print 代理指挥
    try:
        code = cmd_detect(args) if args.cmd == "detect" else cmd_run(args)
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"status": "error", "reason": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        code = 1
    sys.exit(code)


if __name__ == "__main__":
    main()
