"""Offline tests for daily_recruit.py: tag snapping, reply parsing, combo choice and the
full flow against a fake recruit screen (frames are built from the real UI templates)."""

from __future__ import annotations

import json
import sys
import unittest
from unittest.mock import patch
from pathlib import Path
from typing import Sequence

import cv2
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from cv_files import read_image
import daily_recruit as drm
from daily_farm import REF_H, REF_W, TEMPLATE_DIR, ScreenDetector
from daily_recruit import REGIONS, SLOT_OFFSETS, TAG_BOXES, TAP, DailyRecruit, best_combo, parse_reply, query_options, snap_tag

JP = REGIONS["jp"]


class Assets:
    """The real UI templates of one client, used to draw the fake screens."""

    def __init__(self, template_dir: Path, top_tag: str) -> None:
        self.det = ScreenDetector(template_dir)
        self.rel = {n: read_image(template_dir / f"{n}.png") for n in ("slot_hire", "slot_start", "slot_running")}
        idx = json.loads((template_dir / "recruit_tags" / "index.json").read_text(encoding="utf-8"))
        self.tag_img = {lab: read_image(template_dir / "recruit_tags" / f) for f, lab in idx.items()}
        self.tag_img[top_tag] = np.random.default_rng(6).integers(0, 255, (42, 160, 3), dtype=np.uint8)  # not in the library
        self.top_tag = top_tag
        self.rel_box = json.loads((template_dir / "templates.json").read_text(encoding="utf-8"))["search"]


CN_ASSETS = Assets(TEMPLATE_DIR, "高级资深干员")
JP_ASSETS = Assets(JP.template_dir, JP.top_tag)
DET = CN_ASSETS.det


def canvas() -> np.ndarray:
    return np.full((REF_H, REF_W, 3), 60, dtype=np.uint8)


def paste_box(bgr: np.ndarray, name: str, det: ScreenDetector = DET) -> None:
    x0, y0, x1, y1 = det.boxes[name]
    bgr[y0:y1, x0:x1] = det.templates[name]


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


def fake_combos_jp(tags: Sequence[str]) -> list:
    if "先鋒タイプ" in tags and "COST回復" in tags:
        return [(["先鋒タイプ", "COST回復"], [5])]
    return []


class TestHelpers(unittest.TestCase):
    def test_snap(self) -> None:
        self.assertEqual(snap_tag("近卫千员"), "近卫干员")
        self.assertEqual(snap_tag("远 程 位"), "远程位")
        self.assertEqual(snap_tag("费用回"), "费用回复")
        self.assertIsNone(snap_tag(""))
        self.assertIsNone(snap_tag("ABC"))

    def test_snap_jp(self) -> None:
        self.assertEqual(snap_tag("先鋒タイフ", JP), "先鋒タイプ")
        self.assertEqual(snap_tag("COST回復", JP), "COST回復")
        self.assertEqual(snap_tag("上級エリ一ト", JP), "上級エリート")
        self.assertEqual(snap_tag("遠距離", JP), "遠距離")
        self.assertIsNone(snap_tag("距離", JP))  # 近距離 / 遠距離 tie

    def test_query_options_jp_maps_names(self) -> None:
        tags = ["先鋒タイプ", "支援", "上級エリート"]
        reply = "先鋒+支援 ->★5\nズィマー\n上級エリート ->★6\nエクシア\n"
        with patch("recruit_api.query_tags", return_value={"reply": reply}) as api:
            r = query_options(tags, JP).combos
        api.assert_called_once_with(tags, pickup_operators=["GALLUS²"])
        self.assertEqual(r, [(["先鋒タイプ", "支援"], [5]), (["上級エリート"], [6])])

    def test_parse_reply(self) -> None:
        r = parse_reply("远程位+防护 ->★5\nビーズワクス\n防护+位移 ->★5\nクロワッサン\n位移 ->★4,5\nクロワッサン\n")
        self.assertEqual(r, [(["远程位", "防护"], [5]), (["防护", "位移"], [5]), (["位移"], [4, 5])])
        self.assertEqual(parse_reply(""), [])

    def test_best_combo(self) -> None:
        self.assertEqual(best_combo([(["位移"], [4, 5]), (["远程位", "防护"], [5])]), (["远程位", "防护"], 5))
        self.assertEqual(best_combo([(["A", "B"], [5]), (["C"], [5])]), (["C"], 5))  # fewer tags on a tie
        self.assertIsNone(best_combo([(["支援机械"], [1]), (["X"], [3, 4])]))


class FakeRecruit:
    def __init__(self, slots: Sequence[str], tag_sets: Sequence[Sequence[str | None]], refresh_left: int = 3, screen: str = "home",
                 assets: Assets = CN_ASSETS):
        self.a = assets
        self.slots = list(slots)
        self.tag_sets = [list(t) for t in tag_sets]  # dealt in order: each slot opening / refresh takes the next set
        self.refresh_left = refresh_left
        self.screen = screen
        self.cur = -1
        self.tags: list[str | None] = []
        self.sel = [False] * 5
        self.hour = 1
        self.minute = 0
        self.ignore_hour_taps = 0
        self.ignore_hour_up_taps = 0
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
            paste_box(bgr, "home", self.a.det)
        elif s == "list":
            paste_box(bgr, "recruit_list", self.a.det)
            for i, st in enumerate(self.slots):
                dx, dy = SLOT_OFFSETS[i]
                x0, y0, x1, y1 = self.a.rel_box[f"slot_{st}"]
                bgr[y0 + dy : y1 + dy, x0 + dx : x1 + dx] = self.a.rel[f"slot_{st}"]
        elif s in ("setup", "refresh_confirm"):
            paste_box(bgr, "recruit_setup", self.a.det)
            if self.refresh_left > 0:
                paste_box(bgr, "recruit_refresh_on", self.a.det)
            if self.hour == 9:
                paste_box(bgr, "recruit_hour_09", self.a.det)
            elif self.hour == 1 and "recruit_hour_01" in self.a.det.templates:
                paste_box(bgr, "recruit_hour_01", self.a.det)
            for k, (x0, y0, x1, y1) in enumerate(TAG_BOXES):
                if self.sel[k]:
                    bgr[y0:y1, x0:x1] = (255, 0, 0)
                elif self.tags[k]:
                    bgr[y0 + 8 : y1 - 8, x0 + 10 : x1 - 10] = self.a.tag_img[self.tags[k]]
            if s == "refresh_confirm":
                paste_box(bgr, "refresh_confirm", self.a.det)
        elif s == "skip":
            paste_box(bgr, "recruit_skip", self.a.det)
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
            if near(xy, TAP["hour_up"]):
                if self.ignore_hour_up_taps:
                    self.ignore_hour_up_taps -= 1
                    return
                self.hour = 1 if self.hour == 9 else self.hour + 1
            elif near(xy, TAP["minute_down"]):
                self.minute = (self.minute - 10) % 60
            elif near(xy, TAP["minute_up"]):
                self.minute = (self.minute + 10) % 60
            elif near(xy, TAP["hour_down"]):
                if self.ignore_hour_taps:
                    self.ignore_hour_taps -= 1
                    return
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


def make(game: FakeRecruit, combos=fake_combos, ocr_text: str = "", region=REGIONS["cn"]) -> DailyRecruit:
    t = [0.0]

    def sleep(s: float) -> None:
        t[0] += s

    r = DailyRecruit(game, FakeOcr(ocr_text), game.a.det, combos=combos, region=region,
                     sleep=sleep, clock=lambda: t[0], poll_s=0.5)
    r.tag_tpl.append((game.a.top_tag, game.a.tag_img[game.a.top_tag]))
    return r


NONE5 = ["近卫干员", "医疗干员", "群攻", "治疗", "生存"]  # no ★4 combo in fake_combos


class TestFlow(unittest.TestCase):
    def test_hour_tap_retried_only_from_one(self) -> None:
        g = FakeRecruit(["start", "running", "running", "running"], [NONE5])
        g.ignore_hour_taps = 1
        res = make(g).run(refresh=False)
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(g.started, [{"slot": 1, "hour": 9, "tags": []}])

    def test_hour_taps_bounded_without_confirm(self) -> None:
        g = FakeRecruit(["start", "running", "running", "running"], [NONE5])
        g.ignore_hour_taps = 5
        res = make(g).run(refresh=False)
        self.assertEqual(res.status, "needs_attention")
        self.assertEqual(g.ignore_hour_taps, 2)
        self.assertEqual(g.started, [])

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


class TestFlowJP(unittest.TestCase):
    def test_pickup_priority(self):
        tags = ["術師タイプ", "遠距離", "ロボット", "弱化", "治療"]
        reply = "遠距離 ->★1,2,3,4,5\nGALLUS²(他★1が3人)\n術師 ->★1,2,3,4,5\nGALLUS²\n"
        for addition, expected in [
            ("", (["術師タイプ"], None, "GALLUS²")),
            ("ロボット ->★1\nLancet-2, GALLUS²\n術師+ロボット ->★1\nGALLUS²\n", (["術師タイプ", "ロボット"], None, "GALLUS²")),
            ("弱化 ->★1,4,5\nGALLUS²\n", (["弱化"], 4, None)),
            ("弱化 ->★1,4,5\nGALLUS²\n術師+治療 ->★5\n", (["術師タイプ", "治療"], 5, None)),
        ]:
            with patch("recruit_api.query_tags", return_value={"reply": reply + addition}):
                self.assertEqual(drm.choose(query_options(tags, JP), JP), expected)

    def test_pickup_disabled(self):
        with patch.object(drm, "PU_OPERATORS", []), patch("recruit_api.query_tags", return_value={"reply": "ロボット ->★1\nGALLUS²\n"}):
            self.assertIsNone(drm.choose(query_options(["ロボット"], JP), JP))

    def test_pickup_time(self):
        # dropped: hour_up taps the game swallows (seen live: 01 -> 02 -> 02).
        # ocr: None reads the fake clock at every scale; "drop" loses the hour at
        # the first scale (seen live); a fixed list is returned as is.
        for dropped, ocr, ok in ((0, None, True), (1, None, True), (3, None, True), (1, "drop", True),
                                 (0, ["03 : 00 : 00"] * 3, False), (0, ["0? : 50 : 00"] * 3, False),
                                 (0, ["03 : 50 : 00", "08 : 50 : 00", "03 : 50 : 00"], False)):
            with self.subTest(dropped=dropped, ocr=ocr):
                g = FakeRecruit(["start", "running", "running", "running"],
                                [["近距離", "COST回復", "医療タイプ", "遠距離", "治療"]], assets=JP_ASSETS)
                g.ignore_hour_up_taps = dropped
                runner = make(g, combos=None, region=JP)
                clock = lambda: f"{g.hour:02d} : {g.minute:02d} : 00"  # noqa: E731
                if ocr is None:
                    runner.ocr.read = lambda images: [clock()] * len(images)
                elif ocr == "drop":
                    runner.ocr.read = lambda images: [f": {g.minute:02d} : 00"] + [clock()] * (len(images) - 1)
                else:
                    runner.ocr.read = lambda images, ocr=ocr: list(ocr)
                with patch("recruit_api.query_tags", return_value={"reply": "遠距離 ->★1,2,3,4,5\nGALLUS²(他★1が3人)\n"}):
                    res = runner.run()
                self.assertEqual(g.refresh_left, 3)
                self.assertEqual(g.unknown_taps, [])
                if ok:
                    self.assertEqual(res.status, "ok", res.reason)
                    self.assertEqual((g.hour, g.minute), (3, 50))
                    self.assertEqual(res.slots[0].duration, "03:50")
                    self.assertEqual(res.slots[0].pickup, "GALLUS²")
                    self.assertEqual(g.started, [{"slot": 1, "hour": 3, "tags": ["遠距離"]}])
                else:
                    self.assertEqual(res.status, "needs_attention")
                    self.assertEqual(g.started, [])

    def test_hire_and_start(self) -> None:
        g = FakeRecruit(["hire", "running", "running", "running"],
                        [["近距離", "COST回復", "先鋒タイプ", "遠距離", "治療"]], assets=JP_ASSETS)
        res = make(g, combos=fake_combos_jp, region=JP).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(res.hired, 1)
        self.assertEqual(res.slots[0].tags, ["近距離", "COST回復", "先鋒タイプ", "遠距離", "治療"])
        self.assertEqual(g.started, [{"slot": 1, "hour": 9, "tags": ["COST回復", "先鋒タイプ"]}])
        self.assertEqual(g.screen, "home")
        self.assertEqual(g.unknown_taps, [])

    def test_refresh_then_no_tags(self) -> None:
        none5 = ["前衛タイプ", "医療タイプ", "術師タイプ", "先鋒タイプ", "火力"]
        g = FakeRecruit(["start", "running", "running", "running"], [none5] * 4, assets=JP_ASSETS)
        res = make(g, combos=fake_combos_jp, region=JP).run()
        self.assertEqual(res.slots[0].refreshes, 3)
        self.assertEqual(g.started, [{"slot": 1, "hour": 9, "tags": []}])

    def test_top_tag_left_for_user(self) -> None:
        g = FakeRecruit(["start", "running", "running", "running"],
                        [["上級エリート", "COST回復", "先鋒タイプ", "遠距離", "治療"]], assets=JP_ASSETS)
        res = make(g, combos=fake_combos_jp, region=JP).run()
        self.assertEqual(res.slots[0].action, "left_for_user")
        self.assertIn("上級エリート", res.slots[0].note)
        self.assertEqual(g.started, [])

    def test_ocr_fallback_jp(self) -> None:
        g = FakeRecruit(["start", "running", "running", "running"],
                        [[None, "COST回復", "近距離", "遠距離", "治療"]], assets=JP_ASSETS)
        res = make(g, combos=fake_combos_jp, ocr_text="先鋒タイフ", region=JP).run()
        self.assertEqual(res.slots[0].tags[0], "先鋒タイプ")
        self.assertEqual(res.slots[0].chosen, ["先鋒タイプ", "COST回復"])
        self.assertEqual(g.started, [{"slot": 1, "hour": 9, "tags": [None, "COST回復"]}])  # the fake only knows its pictures


if __name__ == "__main__":
    unittest.main()
