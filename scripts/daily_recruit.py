"""Daily public recruitment (公开招募 / 公開求人) on MuMu (1600x900), CN or JP client (--region).

1. Hire every finished slot (聘用候选人 -> SKIP -> tap through).
2. For every empty slot: read the 5 tags (tag templates first, then zh-Hans OCR
   snapped to the tag vocabulary), ask astesiabot (scripts/recruit_api.py) which
   combinations guarantee ★4+, and
   - pick the best guaranteed combination, or
   - refresh the tags while 联络次数 lasts (free), or
   - recruit with no tags.
   JP robot pickups use 03:50 before refreshing. Otherwise use 09:00.
3. A slot showing 高级资深干员 / 上級エリート (possible ★6), or with a tag that cannot
   be read, is left alone for the user.

The JP client has the same layout and tap positions as CN; only the tag words, the
OCR language and the text templates (scripts/templates/mumu-jp-1600x900/) differ.
astesiabot shortens JP class tags in its reply (先鋒タイプ -> 先鋒); they are mapped back.

Never tapped: 立即招募 (uses 加急许可), 停止招募.
Unknown screens -> stop (exit 2) with a screenshot.

Usage:
  python scripts/daily_recruit.py
  python scripts/daily_recruit.py --no-refresh
  python scripts/daily_recruit.py read-tags        # on the recruit setup screen
  python scripts/daily_recruit.py --region jp
"""

from __future__ import annotations

import argparse
import difflib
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

from cv_files import read_image
from daily_base import ScreenRunner, find_all  # noqa: E402
from daily_farm import REF_H, REF_W, TEMPLATE_DIR, NeedsAttention, ScreenDetector, WinOcr, load_cfg, ocr_crop  # noqa: E402

TAGS_CN = (
    "近卫干员 狙击干员 重装干员 医疗干员 辅助干员 术师干员 特种干员 先锋干员 近战位 远程位 新手 资深干员 "
    "高级资深干员 治疗 支援 输出 群攻 减速 生存 防护 削弱 位移 控场 爆发 召唤 快速复活 费用回复 支援机械 元素"
).split()
TAGS_JP = (
    "前衛タイプ 狙撃タイプ 重装タイプ 医療タイプ 補助タイプ 術師タイプ 特殊タイプ 先鋒タイプ 近距離 遠距離 初期 エリート "
    "上級エリート 治療 支援 火力 範囲攻撃 減速 生存 防御 弱化 強制移動 牽制 爆発力 召喚 高速再配置 COST回復 ロボット 元素"
).split()


@dataclass(frozen=True)
class Region:
    name: str
    tags: tuple[str, ...]  # the tag words as the screen shows them
    top_tag: str  # possible ★6: left for the user
    ocr_lang: str
    template_dir: Path
    api_strip: str = ""  # suffix astesiabot drops from tags in its reply
    ocr_fixes: tuple[tuple[str, str], ...] = ()

    def to_api(self, tag: str) -> str:
        return tag.removesuffix(self.api_strip) if self.api_strip else tag

    def from_api(self, name: str) -> str:
        return next((t for t in self.tags if self.to_api(t) == name), name)


REGIONS = {
    "cn": Region("cn", tuple(TAGS_CN), "高级资深干员", "zh-Hans-CN", TEMPLATE_DIR, ocr_fixes=(("千", "干"),)),
    "jp": Region("jp", tuple(TAGS_JP), "上級エリート", "ja-JP", SCRIPTS_DIR / "templates" / "mumu-jp-1600x900", api_strip="タイプ"),
}
CN = REGIONS["cn"]
TOP_TAG = CN.top_tag
GALLUS2 = "GALLUS²"
PU_OPERATORS = [GALLUS2]  # JP ★1 robots, in preference order. [] disables pickups.

TAP = {
    "home_recruit": (1295, 640),
    "back": (55, 48),
    "center": (800, 450),  # gap between the slot cards on the list; also taps through the result
    "skip": (1530, 55),
    "hour_down": (562, 370),
    "hour_up": (562, 185),
    "minute_down": (770, 370),
    "minute_up": (770, 185),
    "refresh": (1212, 510),
    "refresh_ok": (1053, 618),
    "confirm": (1222, 727),
    "cancel": (1222, 808),
}
SLOT_OFFSETS = ((0, 0), (790, 0), (0, 347), (790, 347))
SLOT_HIRE_TAP = (405, 477)  # slot 1; add the slot offset
SLOT_START_TAP = (405, 380)
TAG_BOXES = ((470, 450, 650, 508), (678, 450, 858, 508), (887, 450, 1067, 508), (470, 540, 650, 598), (678, 540, 858, 598))
TAG_TEMPLATE_TH = 0.9
TAG_TEMPLATE_MARGIN = 0.03  # best must beat the runner-up by this (JP 近距離 / 遠距離 score ~0.93 against each other)
TAG_OCR_VARIANTS = ((2, False), (3, False), (3, True), (2, True))
MAX_REFRESH = 3


# ----------------------------------------------------------------------------- pure helpers


def snap_tag(text: str, region: Region = CN) -> str | None:
    t = re.sub(r"\s+", "", text)
    for a, b in region.ocr_fixes:
        t = t.replace(a, b)
    if not t:
        return None
    ranked = sorted(((difflib.SequenceMatcher(None, t, v).ratio(), v) for v in region.tags), reverse=True)
    (r1, best), (r2, _) = ranked[0], ranked[1]
    if r1 < 0.5 or r1 == r2:  # a tie (e.g. JP "距離" -> 近距離 / 遠距離) is not a reading
        return None
    return best


def parse_reply(reply: str) -> list[tuple[list[str], list[int]]]:
    """astesiabot reply lines 'A+B ->★4,5' -> [(['A','B'], [4, 5]), ...] (operator lines are skipped)."""
    out = []
    for line in reply.splitlines():
        m = re.match(r"^(.+?)\s*->\s*★([\d,]+)\s*$", line.strip())
        if m:
            out.append((m.group(1).split("+"), [int(x) for x in m.group(2).split(",")]))
    return out


def best_combo(combos: Sequence[tuple[list[str], list[int]]], min_star: int = 4) -> tuple[list[str], int] | None:
    """Highest guaranteed star (>= min_star); ties -> fewer tags. ★1-only (robot) combos are ignored."""
    cands = [(min(stars), -len(tags), tags) for tags, stars in combos if min(stars) >= min_star]
    if not cands:
        return None
    star, _, tags = max(cands, key=lambda c: (c[0], c[1]))
    return tags, star


@dataclass
class Options:
    combos: list[tuple[list[str], list[int]]]
    pickup: tuple[list[str], str] | None = None


def query_options(tags: Sequence[str], region: Region = CN) -> Options:
    from recruit_api import query_tags

    targets = PU_OPERATORS if region.name == "jp" else []
    # The API accepts full JP class names, but shortens them in its reply.
    reply = query_tags(list(tags), pickup_operators=targets)["reply"]
    options = Options([])
    candidates = []
    lines = reply.splitlines() + [""]
    for line, detail in zip(lines, lines[1:]):
        for names, stars in parse_reply(line):
            combo = [region.from_api(n) for n in names]
            options.combos.append((combo, stars))
            if 1 not in stars or not targets:
                continue
            # Mixed pools show e.g. GALLUS²(他★1が3人). Robot-only pools list names.
            robots = re.sub(r"\(他★1が\d+人\)", "", detail).split(", ")
            extra = re.search(r"他★1が(\d+)人", detail)
            count = len(robots) + (int(extra[1]) if extra else 0)
            for priority, target in enumerate(targets):
                if target in robots:
                    candidates.append((priority, stars != [1], count, len(combo), combo, target))
    if candidates:
        *_, combo, target = min(candidates)
        options.pickup = combo, target
    return options


def choose(options: Options, region: Region) -> tuple[list[str], int | None, str | None] | None:
    combos = options.combos
    if region.name == "jp":
        # ★1/2 in pickup replies cannot appear at nine hours.
        combos = [(tags, [s for s in stars if s >= 3]) for tags, stars in combos if max(stars) >= 3]
    regular = best_combo(combos)
    if regular:
        return *regular, None
    if options.pickup:
        tags, target = options.pickup
        return tags, None, target
    return None


def tag_selected(bgr: np.ndarray, box: tuple[int, int, int, int]) -> bool:
    x0, y0, x1, y1 = box
    reg = bgr[y0:y1, x0:x1].astype(int)
    return float(((reg[..., 0] > 170) & (reg[..., 2] < 80)).mean()) > 0.4  # selected tags turn blue


# ----------------------------------------------------------------------------- runner


@dataclass
class SlotReport:
    slot: int
    action: str = ""
    tags: list[str | None] = field(default_factory=list)
    chosen: list[str] = field(default_factory=list)
    guaranteed: int | None = None
    pickup: str | None = None
    duration: str | None = None
    refreshes: int = 0
    note: str = ""


@dataclass
class RecruitResult:
    status: str = "ok"
    reason: str = ""
    hired: int = 0
    slots: list[SlotReport] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    screenshots: list[str] = field(default_factory=list)


class DailyRecruit(ScreenRunner):
    TAP = TAP

    def __init__(self, be: Any, ocr: Any, detector: ScreenDetector, save_dir: Path | None = None,
                 combos: Callable[[Sequence[str]], list] | None = None, region: Region = CN,
                 template_dir: Path | None = None, **kw: Any) -> None:
        super().__init__(be, ocr, detector, save_dir, **kw)
        self.region = region
        self.options = (lambda tags: Options(combos(tags))) if combos else (lambda tags: query_options(tags, region))
        template_dir = template_dir or region.template_dir
        meta = json.loads((template_dir / "templates.json").read_text(encoding="utf-8"))
        self.rel = meta["search"]
        self.rel_tpl = {n: read_image(template_dir / f"{n}.png") for n in ("slot_hire", "slot_start", "slot_running")}
        idx = json.loads((template_dir / "recruit_tags" / "index.json").read_text(encoding="utf-8"))
        self.tag_tpl = [(lab, read_image(template_dir / "recruit_tags" / f)) for f, lab in idx.items()]
        self.result = RecruitResult()

    # -- reading
    def slot_state(self, bgr: np.ndarray, i: int) -> str:
        dx, dy = SLOT_OFFSETS[i]
        for state in ("hire", "start", "running"):
            x0, y0, x1, y1 = self.rel[f"slot_{state}"]
            if find_all(bgr, self.rel_tpl[f"slot_{state}"], (x0 + dx - 20, y0 + dy - 20, x1 + dx + 20, y1 + dy + 20), 0.85):
                return state
        return "unknown"

    def read_tags(self, bgr: np.ndarray) -> list[str | None]:
        tags: list[str | None] = []
        pending = []
        for i, (x0, y0, x1, y1) in enumerate(TAG_BOXES):
            reg = bgr[y0:y1, x0:x1]
            ranked = sorted(((cv2.minMaxLoc(cv2.matchTemplate(reg, t, cv2.TM_CCOEFF_NORMED))[1], lab) for lab, t in self.tag_tpl
                             if t.shape[0] <= reg.shape[0] and t.shape[1] <= reg.shape[1]), reverse=True) + [(0.0, None)] * 2
            (s1, lab1), (s2, _) = ranked[0], ranked[1]
            tags.append(lab1 if s1 >= TAG_TEMPLATE_TH and s1 - s2 >= TAG_TEMPLATE_MARGIN else None)
            if tags[-1] is None:
                pending.append(i)
        if pending:
            imgs = [ocr_crop(bgr, TAG_BOXES[i], s, bw) for i in pending for s, bw in TAG_OCR_VARIANTS]
            texts = self.ocr.read(imgs)
            n = len(TAG_OCR_VARIANTS)
            for k, i in enumerate(pending):
                votes = [snap_tag(t, self.region) for t in texts[k * n : (k + 1) * n]]
                counts = {v: votes.count(v) for v in set(votes) if v}
                if counts:
                    lab, c = max(counts.items(), key=lambda kv: kv[1])
                    if c >= 2:
                        tags[i] = lab
        return tags

    # -- steps
    def open_list(self) -> None:
        scr, _ = self.wait_seen(["home", "recruit_list"], 10)
        if scr == "home":
            self.sleep(1.0)
            self.tap_expect("home_recruit", ["recruit_list"], "home", timeout_s=8)
        self.sleep(1.0)

    def hire(self, i: int) -> None:
        dx, dy = SLOT_OFFSETS[i]
        self.tap(f"hire_{i + 1}", (SLOT_HIRE_TAP[0] + dx, SLOT_HIRE_TAP[1] + dy))
        # Wait for SKIP only: right after the tap the recruit list is still shown, so
        # accepting it here would count the hire before the animation even starts.
        name, _ = self.wait_seen(["recruit_skip"], 12, optional=True)
        if name == "recruit_skip":
            self.tap("skip")
            self.sleep(2.5)
        for _ in range(6):  # operator splash; a new operator can need an extra tap
            name, bgr = self.wait_seen(["recruit_list"], 2.5, optional=True)
            if name:
                break
            self.tap("center")
        else:
            self.snapshot(bgr, f"hire_{i + 1}_stuck")
            raise NeedsAttention(f"slot {i + 1}: did not return to the recruit list after hiring")
        self.result.hired += 1

    def start(self, i: int, refresh: bool) -> SlotReport:
        rep = SlotReport(slot=i + 1)
        dx, dy = SLOT_OFFSETS[i]
        self.tap_expect(f"start_{i + 1}", ["recruit_setup"], "recruit_list", xy=(SLOT_START_TAP[0] + dx, SLOT_START_TAP[1] + dy))
        self.sleep(1.0)
        choice = None
        while True:
            bgr = self.frame()
            tags = self.read_tags(bgr)
            rep.tags = tags
            self.log.append(f"slot {i + 1} tags {tags}")
            unread = [k + 1 for k, t in enumerate(tags) if t is None]
            top = self.region.top_tag
            if top in tags or unread:  # an unreadable tag could be the ★6 tag: never refresh it away
                rep.action = "left_for_user"
                rep.note = f"{top} (possible ★6)" if top in tags else f"unreadable tag(s) at {unread}"
                self.snapshot(bgr, f"slot{i + 1}_left_for_user")
                self.tap("cancel")
                self.wait_seen(["recruit_list"], 8)
                return rep
            known = [t for t in tags if t]
            try:
                choice = choose(self.options(known), self.region)
            except Exception as e:  # noqa: BLE001  (network): no refresh on a guess
                rep.note = f"recruit API failed: {type(e).__name__}"
                choice = None
                break
            if choice or not refresh or rep.refreshes >= MAX_REFRESH or not self.seen(bgr, "recruit_refresh_on"):
                break
            name, _ = self.tap_expect("refresh", ["refresh_confirm"], "recruit_setup", optional=True)
            if not name:
                break
            self.tap("refresh_ok")
            self.wait_seen(["recruit_setup"], 8)
            self.sleep(2.0)
            rep.refreshes += 1
        if choice:
            tags_sel, star, rep.pickup = choice
            for t in tags_sel:
                k = rep.tags.index(t)
                self.tap(f"tag_{t}", ((TAG_BOXES[k][0] + TAG_BOXES[k][2]) // 2, (TAG_BOXES[k][1] + TAG_BOXES[k][3]) // 2))
                self.sleep(0.6)
            rep.chosen, rep.guaranteed = list(tags_sel), star
        bgr = self.set_pickup_time(i) if rep.pickup else self.set_nine_hours(i, bgr)
        rep.duration = "03:50" if rep.pickup else "09:00"
        sel = [rep.tags[k] for k, box in enumerate(TAG_BOXES) if tag_selected(bgr, box)]
        if sorted(t for t in sel if t) != sorted(rep.chosen):
            self.snapshot(bgr, f"slot{i + 1}_tags")
            raise NeedsAttention(f"slot {i + 1}: selected {sel}, wanted {rep.chosen}")
        self.tap_expect("confirm", ["recruit_list"], "recruit_setup", timeout_s=6)
        rep.action = "started"
        self.sleep(1.0)
        return rep

    def set_pickup_time(self, i: int) -> np.ndarray:
        # Read the clock before every tap: a tap can be swallowed (seen live
        # 2026-12-19: two hour_up taps 0.6 s apart gave 02:50), so step toward
        # 03:50 one tap at a time and stop on any reading we cannot trust.
        # The whole clock in one crop: Windows OCR reads a lone "01" as nothing,
        # but "01 : 00 : 00" fine (checked live 2026-12-19).
        box = (490, 235, 1040, 335)
        readings: list[str] = []
        # Each scale sometimes drops the hour (": 50 : 00"), so take a value that
        # at least two scales agree on, stop if any two disagree, and re-read
        # without tapping when fewer than two parse.
        for _ in range(10):
            bgr = self.frame()
            if not self.seen(bgr, "recruit_setup"):
                break
            readings = self.ocr.read([ocr_crop(bgr, box, scale, False) for scale in (1, 2, 3)])
            hm = [m.groups() for t in readings
                  if (m := re.match(r"(\d\d):(\d\d)", re.sub(r"\s", "", t).replace("O", "0").replace("：", ":")))]
            if len(set(hm)) > 1:
                break
            if len(hm) < 2:
                self.sleep(0.5)
                continue
            hour, minute = int(hm[0][0]), int(hm[0][1])
            if (hour, minute) == (3, 50):
                return bgr
            if hour < 3:
                key = "hour_up"
            elif hour > 3:
                key = "hour_down"
            elif minute == 0:
                key = "minute_down"
            else:
                key = "minute_up"
            self.tap(key)
            self.sleep(0.8)
        self.snapshot(bgr, f"slot{i + 1}_time")
        raise NeedsAttention(f"slot {i + 1}: cannot verify 03:50 ({readings})")

    def set_nine_hours(self, i: int, bgr: np.ndarray) -> np.ndarray:
        # A refresh toast can swallow the tap. A second decrement from 09
        # would select 08, so retry only on a positively identified 01.
        for attempt in range(3):
            if attempt and not ("recruit_hour_01" in self.det.templates
                                and self.seen(bgr, "recruit_setup")
                                and self.seen(bgr, "recruit_hour_01")):
                break
            self.tap("hour_down")
            self.sleep(0.8)
            ready, bgr = self.wait_seen(["recruit_hour_09"], 1.5, optional=True)
            if ready:
                break
        if not self.seen(bgr, "recruit_hour_09"):
            self.snapshot(bgr, f"slot{i + 1}_time")
            raise NeedsAttention(f"slot {i + 1}: time is not 09:00:00")
        return bgr

    def run(self, refresh: bool = True, go_home: bool = True) -> RecruitResult:
        r = self.result
        try:
            self.open_list()
            for i in range(4):
                bgr = self.frame()
                if self.slot_state(bgr, i) == "hire":
                    self.hire(i)
            for i in range(4):
                bgr = self.frame()
                state = self.slot_state(bgr, i)
                if state == "start":
                    r.slots.append(self.start(i, refresh))
                else:
                    r.slots.append(SlotReport(slot=i + 1, action=state))
            if go_home:
                self.tap("back")
                self.wait_seen(["home"], 10)
        except NeedsAttention as e:
            r.status, r.reason = "needs_attention", str(e)
        return r


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--profile", default="knowledge/profiles/mumu-cn.json")
    p.add_argument("--region", choices=sorted(REGIONS), default="cn", help="Game client: cn (大陆版) or jp (日本版)")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("read-tags", help="Read the tags on the current recruit setup screen")
    p.add_argument("--no-refresh", action="store_true", help="Do not use 联络次数 to refresh tags")
    p.add_argument("--stay", action="store_true", help="Stay on the recruit list at the end")
    p.add_argument("--save-dir", default=None)
    args = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from ak_backend import open_backend

    save_dir = Path(args.save_dir) if args.save_dir else Path("tmp") / "daily_recruit" / time.strftime("%Y%m%d_%H%M%S")
    try:
        with open_backend(load_cfg(args.profile)) as be:
            region = REGIONS[args.region]
            runner = DailyRecruit(be, WinOcr(lang=region.ocr_lang), ScreenDetector(region.template_dir), save_dir=save_dir,
                                  region=region)
            if args.cmd == "read-tags":
                tags = runner.read_tags(runner.frame())
                options = query_options([t for t in tags if t], region)
                print(json.dumps({"tags": tags, **vars(options)}, ensure_ascii=False))
                sys.exit(0)
            res = runner.run(refresh=not args.no_refresh, go_home=not args.stay)
        out = {k: v for k, v in res.__dict__.items() if k != "slots"}
        out["slots"] = [s.__dict__ for s in res.slots]
        out["log"] = runner.log
        print(json.dumps(out, ensure_ascii=False, indent=1))
        code = 0 if res.status == "ok" else 2
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"status": "error", "reason": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        code = 1
    sys.exit(code)


if __name__ == "__main__":
    main()
