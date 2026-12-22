"""Offline tests for base_queue.py: name matching, screen checks on real screenshots
(picker and queue editor, MuMu CN 2026-12-09) and the picking flow with a fake device."""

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

from cv_files import read_image
import base_queue as bq

DATA = SCRIPTS_DIR / "testdata" / "base_queue"
PICKER = read_image(DATA / "picker.jpg")  # 制造站2 queue 1: 米格鲁・阿兰娜・石英 selected
EDITOR = read_image(DATA / "editor.jpg")  # 制造站4, queue 1 not on duty yet
TABLE = bq.load_class_table()


class NameMatching(unittest.TestCase):
    def test_exact_and_noise(self) -> None:
        pool = ["德克萨斯", "拉普兰德", "冻河"]
        self.assertEqual(bq.best_name("德克萨斯", pool), ("德克萨斯", 1.0))
        self.assertEqual(bq.best_name(" 《冻河」", pool)[0], "冻河")
        self.assertEqual(bq.best_name("", pool), (None, 0.0))

    def test_unique_first_char_in_class(self) -> None:
        pool = [n for n, c in TABLE.items() if c == "SNIPER"]
        self.assertEqual(bq.best_name("丨铅", pool)[0], "铅踝")

    def test_first_char_tie_broken_by_target(self) -> None:
        pool = [n for n, c in TABLE.items() if c == "PIONEER"]
        self.assertTrue(sum(1 for n in pool if n.startswith("夜")) > 1)
        self.assertEqual(bq.best_name("夜兀", pool, targets=["夜刀"]), ("夜刀", 0.55))

    def test_same_name(self) -> None:
        self.assertTrue(bq.same_name("白面号鸟", "白面鸮"))
        self.assertTrue(bq.same_name("历阵锐枪芬", "历阵锐枪芬"))
        self.assertFalse(bq.same_name("", "芬"))
        self.assertFalse(bq.same_name("梓兰", "遥"))


class Parsing(unittest.TestCase):
    def test_room_no(self) -> None:
        self.assertEqual(bq.parse_room_no("房间9/13"), 9)
        self.assertEqual(bq.parse_room_no("房间 l2 / 13"), 12)
        self.assertIsNone(bq.parse_room_no("制造站"))

    def test_queue_count(self) -> None:
        self.assertEqual(bq.parse_queue_count("预设队列（2/3）"), 2)
        self.assertEqual(bq.parse_queue_count("预设队列 (3/3)"), 3)

    def test_group_by_class(self) -> None:
        g = bq.group_by_class(["铅踝", "米格鲁", "裁度", "不存在"], TABLE)
        self.assertEqual(g, {"SNIPER": ["铅踝"], "TANK": ["米格鲁"], "SPECIAL": ["裁度"], "ALL": ["不存在"]})

    def test_class_table(self) -> None:
        self.assertGreater(len(TABLE), 400)
        self.assertEqual(set(TABLE.values()), set(bq.CLASS_Y) - {"ALL"})
        for n, c in {"芬": "PIONEER", "遥": "SUPPORT", "宴": "WARRIOR", "THRM-EX": "SPECIAL"}.items():
            self.assertEqual(TABLE[n], c)


class Screens(unittest.TestCase):
    def test_cards_and_selection(self) -> None:
        cards = bq.find_cards(PICKER)
        self.assertEqual(len(cards), 12)
        self.assertEqual([(c.col, c.row) for c in cards if bq.is_selected(PICKER, c)], [(0, 0), (0, 1), (1, 0)])
        self.assertEqual(cards[0].tap, (cards[0].left + bq.CARD_W // 2, 250))

    def test_picker_vs_editor(self) -> None:
        self.assertTrue(bq.picker_open(PICKER))
        self.assertFalse(bq.class_bar_open(PICKER))
        self.assertFalse(bq.picker_open(EDITOR))
        self.assertTrue(bq.q1_swap_enabled(EDITOR))
        self.assertEqual(bq.find_cards(EDITOR), [])

    def test_page_shift(self) -> None:
        moved = np.roll(PICKER, -180, axis=1)
        self.assertAlmostEqual(bq.page_shift(PICKER, moved), 180, delta=3)
        self.assertLess(bq.page_shift(PICKER, PICKER), 5)


class Sheet(unittest.TestCase):
    def test_stack_and_assign(self) -> None:
        crops = [np.full((40, 60), 0, np.uint8), np.full((30, 90), 0, np.uint8)]
        sheet, spans = bq.stack_sheet(crops)
        self.assertEqual(sheet.shape, (70, 170))
        self.assertEqual(spans, [(0, 40), (40, 70)])
        lines = [(45, 66, "褐抹"), (2, 38, "调香"), (5, 30, "归")]
        self.assertEqual(bq.assign_lines(lines, spans), ["调香归", "褐抹"])


class Prefix(unittest.TestCase):
    def test_strip(self) -> None:
        self.assertEqual(bq.strip_prefix("干 员 芬"), "芬")
        self.assertEqual(bq.strip_prefix("名 称 · 宴"), "宴")
        self.assertEqual(bq.strip_prefix("员褐果"), "褐果")
        self.assertEqual(bq.strip_prefix("代号宴"), "宴")
        self.assertEqual(bq.strip_prefix("石英"), "石英")

    def test_majority(self) -> None:
        self.assertEqual(bq.majority(["宴", "", "昱", "宴"]), "宴")
        self.assertEqual(bq.majority(["", ""]), "")

    def test_with_prefix_widens_crop(self) -> None:
        g = np.full((60, 80), 255, np.uint8)
        g[20:40, 30:50] = 0
        out = bq.with_prefix(g)
        self.assertGreater(out.shape[1], 2 * 28)
        self.assertEqual(bq.with_prefix(np.full((60, 80), 255, np.uint8)).shape, (60, 80))


class FakeOcr:
    """read() gets the tight crops of all cards, the wide ones, then the prefixed ones."""

    def __init__(self, names: Sequence[str], panel: str) -> None:
        self.names = list(names)
        self.panel = panel

    def read(self, images: Sequence[np.ndarray]) -> list[str]:
        if len(images) == 4:  # panel: three prefixed crops, then the plain one
            return ["名称：" + self.panel if self.panel else "", "", "代号" + self.panel if self.panel else "", ""]
        k = len(images) // 3
        return (self.names[:k] * 3)[: len(images)]


class FakeBe:
    def __init__(self, frame: np.ndarray) -> None:
        self.frame = frame
        self.taps: list[tuple[int, int]] = []

    def capture_full(self) -> np.ndarray:
        return cv2.cvtColor(self.frame, cv2.COLOR_BGR2RGB)  # the device returns RGB

    def click_rel(self, rx: float, ry: float, hold_ms: float = 18.0, force: bool = False) -> dict:
        self.taps.append((round(rx * bq.REF_W), round(ry * bq.REF_H)))
        return {}

    def drag_rel(self, *a, **k) -> dict:
        return {}


class Picking(unittest.TestCase):
    NAMES = ["米格鲁", "阿兰娜", "石英", "酒神", "引星棘刺", "冬时", "阿罗玛", "杏仁", "雪猎", "裁度", "野鬃", "洋灰"]

    def test_read_page(self) -> None:
        p = bq.QueuePicker(FakeBe(PICKER), FakeOcr(self.NAMES, ""), TABLE, sleep=lambda s: None)
        page = p.read_page(PICKER, list(TABLE), ["酒神"])
        self.assertEqual([e["name"] for e in page], self.NAMES)
        self.assertEqual([e["selected"] for e in page][:4], [True, True, True, False])

    def test_try_card_verifies_with_panel(self) -> None:
        be = FakeBe(PICKER)
        p = bq.QueuePicker(be, FakeOcr(self.NAMES, "冬时"), TABLE, sleep=lambda s: None)
        entry = next(e for e in p.read_page(PICKER, list(TABLE), []) if e["name"] == "酒神")
        res = bq.PickResult()
        self.assertFalse(p.try_card(entry, res))  # panel shows another name -> undo
        self.assertEqual(be.taps, [entry["card"].tap, entry["card"].tap])
        self.assertFalse(res.taps[0]["ok"])

    def test_try_card_falls_back_to_frame(self) -> None:
        p = bq.QueuePicker(FakeBe(PICKER), FakeOcr(self.NAMES, ""), TABLE, sleep=lambda s: None)
        page = p.read_page(PICKER, list(TABLE), [])
        self.assertTrue(p.try_card(page[0], bq.PickResult()))  # 米格鲁: selected (blue frame)
        self.assertFalse(p.try_card(page[3], bq.PickResult()))  # 酒神: no frame


if __name__ == "__main__":
    unittest.main()
