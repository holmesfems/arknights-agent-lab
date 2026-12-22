"""Offline tests for daily_shop.py against a fake credit shop (frames built from the real UI templates)."""

from __future__ import annotations

import json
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
from daily_farm import REF_H, REF_W, TEMPLATE_DIR, ScreenDetector
from daily_shop import CELL_DX, CELL_DY, CELL_X, CELL_Y, TAP, DailyShop

DET = ScreenDetector()
SOLD = read_image(TEMPLATE_DIR / "shop_sold.png")
SOLD_BOX = json.loads((TEMPLATE_DIR / "templates.json").read_text(encoding="utf-8"))["search"]["shop_sold"]


def canvas() -> np.ndarray:
    return np.full((REF_H, REF_W, 3), 60, dtype=np.uint8)


def paste_box(bgr: np.ndarray, name: str) -> None:
    x0, y0, x1, y1 = DET.boxes[name]
    bgr[y0:y1, x0:x1] = DET.templates[name]


def near(xy: tuple[int, int], target: tuple[int, int], tol: int = 25) -> bool:
    return abs(xy[0] - target[0]) <= tol and abs(xy[1] - target[1]) <= tol


class FakeShop:
    def __init__(self, prices: Sequence[int], credits: int = 300, claimable: int = 200, sold: Sequence[int] = (),
                 paid: Sequence[int] = (), screen: str = "home"):
        self.prices, self.credits, self.claimable = list(prices), credits, claimable
        self.sold = set(sold)  # 0-based cells
        self.paid = set(paid)  # cells priced in something other than credits
        self.screen = screen
        self.cell = -1
        self.after = ""
        self.bought: list[int] = []
        self.taps: list[tuple[str, tuple[int, int]]] = []
        self.unknown_taps: list[tuple[str, tuple[int, int]]] = []

    def capture_full(self) -> np.ndarray:
        return cv2.cvtColor(self.render(), cv2.COLOR_BGR2RGB)

    def render(self) -> np.ndarray:
        s, bgr = self.screen, canvas()
        if s == "home":
            paste_box(bgr, "home")
        elif s == "top":
            paste_box(bgr, "shop_tab_credit")
        elif s == "credit":
            paste_box(bgr, "shop_credit")
            if self.claimable:
                paste_box(bgr, "shop_claim")
            for k in self.sold:
                dx, dy = round((k % 5) * CELL_DX), (k // 5) * CELL_DY
                x0, y0, x1, y1 = SOLD_BOX
                bgr[y0 + dy : y1 + dy, x0 + dx : x1 + dx] = SOLD
        elif s == "buy":
            paste_box(bgr, "shop_buy")
            paste_box(bgr, "shop_price_label")
            if self.cell not in self.paid:
                paste_box(bgr, "shop_coin")
        elif s == "item_dialog":
            paste_box(bgr, "item_dialog")
        return bgr

    def click_rel(self, rx: float, ry: float) -> None:
        xy = (round(rx * REF_W), round(ry * REF_H))
        s = self.screen
        self.taps.append((s, xy))
        if s == "home" and near(xy, TAP["home_store"]):
            self.screen = "top"
        elif s == "top" and near(xy, TAP["credit_tab"]):
            self.screen = "credit"
        elif s == "credit":
            if near(xy, TAP["claim"]) and self.claimable:
                self.credits += self.claimable
                self.claimable = 0
                self.screen = "item_dialog"
                return
            if near(xy, TAP["back"]):
                self.screen = "home"
                return
            for k in range(10):
                if near(xy, (CELL_X[k % 5], CELL_Y[k // 5]), 60) and k not in self.sold:
                    self.cell, self.screen = k, "buy"
                    return
            self.unknown_taps.append((s, xy))
        elif s == "buy":
            if near(xy, TAP["buy"]):
                if self.credits >= self.prices[self.cell]:
                    self.credits -= self.prices[self.cell]
                    self.sold.add(self.cell)
                    self.bought.append(self.cell + 1)
                    self.screen = "item_dialog"
            elif near(xy, TAP["close_dialog"]):
                self.screen = "credit"
            else:
                self.unknown_taps.append((s, xy))
        elif s == "item_dialog" and near(xy, TAP["item_dialog_ok"]):
            self.screen = "credit"
        else:
            self.unknown_taps.append((s, xy))


def make(game: FakeShop) -> DailyShop:
    t = [0.0]

    def sleep(s: float) -> None:
        t[0] += s

    return DailyShop(game, None, DET, sleep=sleep, clock=lambda: t[0], poll_s=0.5)


PRICES = [100, 80, 200, 160, 100, 120, 80, 160, 300, 100]


class TestShop(unittest.TestCase):
    def test_claim_and_buy_until_short(self) -> None:
        g = FakeShop(PRICES, credits=640, claimable=200, sold=(2,))
        res = make(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertTrue(res.claimed)
        # 840: 100+80 (skip sold 3) +160+100+120+80+160 = 800 -> 40 left, cell 9 (300) is short
        self.assertEqual(res.bought, [1, 2, 4, 5, 6, 7, 8])
        self.assertEqual(res.sold_out, [3])
        self.assertEqual(res.stopped_at, 9)
        self.assertEqual(g.credits, 40)
        self.assertEqual(g.screen, "home")
        self.assertEqual(g.unknown_taps, [])

    def test_everything_sold(self) -> None:
        g = FakeShop(PRICES, credits=130, claimable=0, sold=range(10), screen="credit")
        res = make(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertFalse(res.claimed)
        self.assertEqual(res.bought, [])
        self.assertEqual(len(res.sold_out), 10)
        self.assertEqual(g.unknown_taps, [])

    def test_buys_all_with_enough_credits(self) -> None:
        g = FakeShop(PRICES, credits=2000, claimable=0)
        res = make(g).run()
        self.assertEqual(res.bought, list(range(1, 11)))
        self.assertIsNone(res.stopped_at)

    def test_non_credit_price_stops(self) -> None:
        g = FakeShop(PRICES, credits=2000, claimable=0, paid=(1,))
        res = make(g).run()
        self.assertEqual(res.status, "needs_attention")
        self.assertEqual(res.bought, [1])
        self.assertEqual(g.screen, "credit")
        self.assertNotIn(2, g.bought)

    def test_claim_only(self) -> None:
        g = FakeShop(PRICES, credits=0, claimable=200)
        res = make(g).run(buy=False)
        self.assertTrue(res.claimed)
        self.assertEqual(g.bought, [])

    def test_unknown_start_screen(self) -> None:
        g = FakeShop(PRICES, screen="blank")
        res = make(g).run()
        self.assertEqual(res.status, "needs_attention")
        self.assertEqual(g.taps, [])


if __name__ == "__main__":
    unittest.main()
