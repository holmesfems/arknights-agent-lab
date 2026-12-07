"""Offline tests for daily_recruit.py: tag snapping, reply parsing, combo choice and the
full flow against a fake recruit screen (frames are built from the real UI templates)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import Sequence

import cv2
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import daily_recruit as drm
from daily_farm import REF_H, REF_W, TEMPLATE_DIR, ScreenDetector
from daily_recruit import SLOT_OFFSETS, TAG_BOXES, TAP, DailyRecruit, best_combo, parse_reply, snap_tag

DET = ScreenDetector()
REL = {n: cv2.imread(str(TEMPLATE_DIR / f"{n}.png")) for n in ("slot_hire", "slot_start", "slot_running")}
_idx = __import__("json").loads((TEMPLATE_DIR / "recruit_tags" / "index.json").read_text(encoding="utf-8"))
TAG_IMG = {lab: cv2.imread(str(TEMPLATE_DIR / "recruit_tags" / f)) for f, lab in _idx.items()}
TAG_IMG["高级资深干员"] = np.random.default_rng(6).integers(0, 255, (42, 160, 3), dtype=np.uint8)  # not in the library
REL_BOX = __import__("json").loads((TEMPLATE_DIR / "templates.json").read_text(encoding="utf-8"))["search"]


def canvas() -> np.ndarray:
    return np.full((REF_H, REF_W, 3), 60, dtype=np.uint8)


def paste_box(bgr: np.ndarray, name: str) -> None:
    x0, y0, x1, y1 = DET.boxes[name]
    bgr[y0:y1, x0:x1] = DET.templates[name]


def near(xy: tuple[int, int], target: tuple[int, int], tol: int = 25) -> bool:
    return abs(xy[0] - target[0]) <= tol and abs(xy[1] - target[1]) <= tol


def fake_combos(tags: Sequence[str]) -> list:
    reply = ""
    if "远程位" in tags and "防护" in tags:
        reply += "远程位+防护 ->★5\nビーズワクス\n"
    if "位移" in tags:
        reply += "位移 ->★4,5\nクロワッサン\n"
    if "新手" in tags:
        reply += "新手 ->★1,2\n"
    return parse_reply(reply)


class TestHelpers(unittest.TestCase):
    def test_snap(self) -> None:
        self.assertEqual(snap_tag("近卫千员"), "近卫干员")
        self.assertEqual(snap_tag("远 程 位"), "远程位")
        self.assertEqual(snap_tag("费用回"), "费用回复")
        self.assertIsNone(snap_tag(""))
        self.assertIsNone(snap_tag("ABC"))

    def test_parse_reply(self) -> None:
        r = parse_reply("远程位+防护 ->★5\nビーズワクス\n防护+位移 ->★5\nクロワッサン\n位移 ->★4,5\nクロワッサン\n")
        self.assertEqual(r, [(["远程位", "防护"], [5]), (["防护", "位移"], [5]), (["位移"], [4, 5])])
        self.assertEqual(parse_reply(""), [])

    def test_best_combo(self) -> None:
        self.assertEqual(best_combo([(["位移"], [4, 5]), (["远程位", "防护"], [5])]), (["远程位", "防护"], 5))
        self.assertEqual(best_combo([(["A", "B"], [5]), (["C"], [5])]), (["C"], 5))  # fewer tags on a tie
        self.assertIsNone(best_combo([(["支援机械"], [1]), (["X"], [3, 4])]))


class FakeRecruit:
    def __init__(self, slots: Sequence[str], tag_sets: Sequence[Sequence[str | None]], refresh_left: int = 3, screen: str = "home"):
        self.slots = list(slots)
        self.tag_sets = [list(t) for t in tag_sets]  # dealt in order: each slot opening / refresh takes the next set
        self.refresh_left = refresh_left
        self.screen = screen
        self.cur = -1
        self.tags: list[str | None] = []
        self.sel = [False] * 5
        self.hour = 1
        self.splash_taps = 0
        self.started: list[dict] = []
        self.hired = 0
        self.taps: list[tuple[str, tuple[int, int]]] = []
        self.unknown_taps: list[tuple[str, tuple[int, int]]] = []

    def deal(self) -> None:
        self.tags = self.tag_sets.pop(0)
        self.sel = [False] * 5

    def capture_full(self) -> np.ndarray:
        return cv2.cvtColor(self.render(), cv2.COLOR_BGR2RGB)

    def render(self) -> np.ndarray:
        s, bgr = self.screen, canvas()
        if s == "home":
            paste_box(bgr, "home")
        elif s == "list":
            paste_box(bgr, "recruit_list")
            for i, st in enumerate(self.slots):
                dx, dy = SLOT_OFFSETS[i]
                x0, y0, x1, y1 = REL_BOX[f"slot_{st}"]
                bgr[y0 + dy : y1 + dy, x0 + dx : x1 + dx] = REL[f"slot_{st}"]
        elif s in ("setup", "refresh_confirm"):
            paste_box(bgr, "recruit_setup")
            if self.refresh_left > 0:
                paste_box(bgr, "recruit_refresh_on")
            if self.hour == 9:
                paste_box(bgr, "recruit_hour_09")
            for k, (x0, y0, x1, y1) in enumerate(TAG_BOXES):
                if self.sel[k]:
                    bgr[y0:y1, x0:x1] = (255, 0, 0)
                elif self.tags[k]:
                    bgr[y0 + 8 : y1 - 8, x0 + 10 : x1 - 10] = TAG_IMG[self.tags[k]]
            if s == "refresh_confirm":
                paste_box(bgr, "refresh_confirm")
        elif s == "skip":
            paste_box(bgr, "recruit_skip")
        return bgr

    def click_rel(self, rx: float, ry: float) -> None:
        xy = (round(rx * REF_W), round(ry * REF_H))
        s = self.screen
        self.taps.append((s, xy))
        if s == "home" and near(xy, TAP["home_recruit"]):
            self.screen = "list"
        elif s == "list":
            for i in range(4):
                dx, dy = SLOT_OFFSETS[i]
                if near(xy, (drm.SLOT_HIRE_TAP[0] + dx, drm.SLOT_HIRE_TAP[1] + dy)) and self.slots[i] == "hire":
                    self.slots[i] = "start"
                    self.hired += 1
                    self.screen = "skip"
                    return
                if near(xy, (drm.SLOT_START_TAP[0] + dx, drm.SLOT_START_TAP[1] + dy)) and self.slots[i] == "start":
                    self.cur, self.hour = i, 1
                    self.deal()
                    self.screen = "setup"
                    return
            if near(xy, TAP["back"]):
                self.screen = "home"
            elif not near(xy, TAP["center"]):
                self.unknown_taps.append((s, xy))
        elif s == "skip" and near(xy, TAP["skip"]):
            self.screen, self.splash_taps = "splash", 0
        elif s == "splash" and near(xy, TAP["center"]):
            self.splash_taps += 1
            if self.splash_taps >= 2:
                self.screen = "list"
        elif s == "setup":
            for k, (x0, y0, x1, y1) in enumerate(TAG_BOXES):
                if x0 <= xy[0] <= x1 and y0 <= xy[1] <= y1:
                    self.sel[k] = not self.sel[k]
                    return
            if near(xy, TAP["hour_down"]):
                self.hour = 9 if self.hour == 1 else self.hour - 1
            elif near(xy, TAP["refresh"]) and self.refresh_left > 0:
                self.screen = "refresh_confirm"
            elif near(xy, TAP["confirm"]):
                self.started.append({"slot": self.cur + 1, "hour": self.hour,
                                     "tags": [t for t, on in zip(self.tags, self.sel) if on]})
                self.slots[self.cur] = "running"
                self.screen = "list"
            elif near(xy, TAP["cancel"]):
                self.screen = "list"
            else:
                self.unknown_taps.append((s, xy))
        elif s == "refresh_confirm" and near(xy, TAP["refresh_ok"]):
            self.refresh_left -= 1
            self.deal()
            self.screen = "setup"
        else:
            self.unknown_taps.append((s, xy))


class FakeOcr:
    def __init__(self, text: str = "") -> None:
        self.text = text

    def read(self, images):
        return [self.text] * len(images)


def make(game: FakeRecruit, combos=fake_combos, ocr_text: str = "") -> DailyRecruit:
    t = [0.0]

    def sleep(s: float) -> None:
        t[0] += s

    r = DailyRecruit(game, FakeOcr(ocr_text), DET, combos=combos, sleep=sleep, clock=lambda: t[0], poll_s=0.5)
    r.tag_tpl.append(("高级资深干员", TAG_IMG["高级资深干员"]))
    return r


NONE5 = ["近卫干员", "医疗干员", "群攻", "治疗", "生存"]  # no ★4 combo in fake_combos


class TestFlow(unittest.TestCase):
    def test_hire_and_start(self) -> None:
        g = FakeRecruit(["hire", "start", "running", "start"],
                        [["远程位", "防护", "近战位", "群攻", "治疗"], ["位移", "近卫干员", "生存", "医疗干员", "新手"],
                         ["先锋干员", "费用回复", "防护", "位移", "远程位"]])
        res = make(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(res.hired, 1)
        self.assertEqual(g.screen, "home")
        self.assertEqual(g.started, [
            {"slot": 1, "hour": 9, "tags": ["远程位", "防护"]},
            {"slot": 2, "hour": 9, "tags": ["位移"]},
            {"slot": 4, "hour": 9, "tags": ["防护", "远程位"]},
        ])
        self.assertEqual([s.action for s in res.slots], ["started", "started", "running", "started"])
        self.assertEqual(res.slots[0].guaranteed, 5)
        self.assertEqual(g.unknown_taps, [])

    def test_refresh_until_out_then_no_tags(self) -> None:
        g = FakeRecruit(["start", "running", "running", "running"], [NONE5] * 3, refresh_left=2)
        res = make(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(res.slots[0].refreshes, 2)
        self.assertEqual(g.refresh_left, 0)
        self.assertEqual(g.started, [{"slot": 1, "hour": 9, "tags": []}])

    def test_refresh_finds_combo(self) -> None:
        g = FakeRecruit(["start", "running", "running", "running"], [NONE5, ["位移", "群攻", "治疗", "生存", "新手"]])
        res = make(g).run()
        self.assertEqual(res.slots[0].refreshes, 1)
        self.assertEqual(g.started, [{"slot": 1, "hour": 9, "tags": ["位移"]}])

    def test_no_refresh(self) -> None:
        g = FakeRecruit(["start", "running", "running", "running"], [NONE5])
        res = make(g).run(refresh=False)
        self.assertEqual(res.slots[0].refreshes, 0)
        self.assertEqual(g.refresh_left, 3)
        self.assertEqual(g.started, [{"slot": 1, "hour": 9, "tags": []}])

    def test_top_operator_left_for_user(self) -> None:
        g = FakeRecruit(["start", "running", "running", "running"], [["高级资深干员", "位移", "群攻", "治疗", "生存"]])
        res = make(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(res.slots[0].action, "left_for_user")
        self.assertEqual(g.started, [])
        self.assertEqual(g.slots[0], "start")

    def test_api_failure_no_refresh(self) -> None:
        def boom(tags):
            raise OSError("network")

        g = FakeRecruit(["start", "running", "running", "running"], [NONE5])
        res = make(g, combos=boom).run()
        self.assertEqual(g.refresh_left, 3)
        self.assertEqual(g.started, [{"slot": 1, "hour": 9, "tags": []}])
        self.assertIn("API", res.slots[0].note)

    def test_ocr_fallback(self) -> None:
        g = FakeRecruit(["start", "running", "running", "running"], [[None, "医疗干员", "群攻", "位移", "生存"]])
        r = make(g, ocr_text="近卫千员")
        res = r.run()
        self.assertEqual(res.slots[0].tags[0], "近卫干员")
        self.assertEqual(g.started, [{"slot": 1, "hour": 9, "tags": ["位移"]}])

    def test_unreadable_tag_left_for_user(self) -> None:
        g = FakeRecruit(["start", "running", "running", "running"], [[None, "医疗干员", "群攻", "治疗", "生存"]])
        res = make(g, ocr_text="???").run()
        self.assertEqual(res.slots[0].action, "left_for_user")
        self.assertIn("unreadable", res.slots[0].note)
        self.assertEqual(g.refresh_left, 3)
        self.assertEqual(g.started, [])

    def test_unknown_start_screen(self) -> None:
        g = FakeRecruit(["start"] * 4, [], screen="blank")
        res = make(g).run()
        self.assertEqual(res.status, "needs_attention")
        self.assertEqual(g.taps, [])


if __name__ == "__main__":
    unittest.main()
