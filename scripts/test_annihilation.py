"""Offline tests for annihilation.py against a fake annihilation screen (frames built from the real UI templates)."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

import cv2
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from annihilation import CONTRACT_BORDER, OCR, TAP, Annihilation, contract_selected
from daily_farm import REF_H, REF_W, ScreenDetector

DET = ScreenDetector()


def paste_box(bgr: np.ndarray, name: str) -> None:
    x0, y0, x1, y1 = DET.boxes[name]
    bgr[y0:y1, x0:x1] = DET.templates[name]


def near(xy: tuple[int, int], target: tuple[int, int], tol: int = 25) -> bool:
    return abs(xy[0] - target[0]) <= tol and abs(xy[1] - target[1]) <= tol


class FakeAnn:
    def __init__(self, weekly: int = 0, sanity: int = 120, cards: int = 7, reward: int = 370, card_on: bool = True,
                 offered: bool = True, todo: bool = True, selected: str = "contract", screen: str = "home"):
        self.weekly, self.sanity, self.cards, self.reward = weekly, sanity, cards, reward
        self.card_on, self.offered, self.todo = card_on, offered, todo
        self.selected = selected  # contract | longterm | none
        self.screen = screen
        self.runs = 0
        self.taps: list[tuple[str, tuple[int, int]]] = []
        self.unknown_taps: list[tuple[str, tuple[int, int]]] = []

    def capture_full(self) -> np.ndarray:
        bgr = np.full((REF_H, REF_W, 3), 60, dtype=np.uint8)
        s = self.screen
        if s == "home":
            paste_box(bgr, "home")
        elif s == "terminal":
            paste_box(bgr, "terminal")
            if self.todo:
                paste_box(bgr, "term_ann_todo")
        elif s in ("ann", "list"):
            if s == "list":
                paste_box(bgr, "ann_list")
            else:
                paste_box(bgr, "ann_weekly")
                if self.selected == "contract":
                    x0, y0, x1, y1 = CONTRACT_BORDER
                    bgr[y0:y1, x0:x1] = (0, 0, 230)
                if self.selected == "none":
                    paste_box(bgr, "ann_quick_switch")
                elif self.selected == "contract" and self.offered and self.cards > 0:
                    paste_box(bgr, "ann_card_on" if self.card_on else "ann_card_off")
        elif s == "confirm":
            paste_box(bgr, "ann_confirm")
            paste_box(bgr, "ann_confirm_text")
        elif s == "result":
            paste_box(bgr, "result")
        elif s == "quicknav":
            paste_box(bgr, "quicknav")
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

    def click_rel(self, rx: float, ry: float) -> None:
        xy = (round(rx * REF_W), round(ry * REF_H))
        s = self.screen
        self.taps.append((s, xy))
        if s == "home" and near(xy, TAP["home_sanity_panel"]):
            self.screen = "terminal"
        elif s == "terminal" and near(xy, TAP["todo_annihilation"]) and self.todo:
            self.screen = "ann"
        elif s == "ann" and near(xy, TAP["card_toggle"]) and self.selected == "contract":
            self.card_on = not self.card_on
        elif s == "ann" and near(xy, TAP["start"]) and self.selected == "contract":
            if self.card_on and self.cards > 0 and self.sanity >= 25:
                self.screen = "confirm"
            else:
                self.unknown_taps.append((s, xy))  # would open a non-proxy dialog
        elif s == "ann" and near(xy, TAP["back"]) and self.selected != "none":
            self.selected = "none"
        elif s == "ann" and near(xy, TAP["quick_switch"]) and self.selected == "none":
            self.screen = "list"
        elif s == "list" and near(xy, TAP["list_contract"]):
            self.screen, self.selected = "ann", "contract"
        elif s in ("ann", "terminal") and near(xy, TAP["nav_home_button"]):
            self.screen = "quicknav"
        elif s == "quicknav" and near(xy, TAP["nav_home_item"]):
            self.screen = "home"
        elif s == "confirm" and near(xy, TAP["confirm"]):
            self.cards -= 1
            self.sanity -= 25
            self.weekly = min(1800, self.weekly + self.reward)
            self.runs += 1
            self.screen = "result"
        elif s == "result" and near(xy, TAP["result_continue"]):
            self.screen = "ann"
        else:
            self.unknown_taps.append((s, xy))


class FakeOcr:
    """Answers the annihilation OCR crops from the fake's state (crop order follows annihilation.OCR)."""

    def __init__(self, game: FakeAnn) -> None:
        self.game = game

    def read(self, images):
        out = []
        for k, variants in OCR.items():
            for _ in variants:
                out.append(f"{self.game.weekly} / 18" if k == "weekly" else f"{self.game.sanity} / 205")
        return out[: len(images)]


def make(game: FakeAnn) -> Annihilation:
    t = [0.0]

    def sleep(s: float) -> None:
        t[0] += s

    return Annihilation(game, FakeOcr(game), DET, sleep=sleep, clock=lambda: t[0], poll_s=0.5)


class TestAnnihilation(unittest.TestCase):
    def test_runs_until_sanity_out(self) -> None:
        g = FakeAnn(sanity=80)
        res = make(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(g.runs, 3)
        self.assertEqual(res.reason, "sanity below one run")
        self.assertEqual(g.screen, "home")
        self.assertEqual(g.unknown_taps, [])

    def test_runs_until_cap(self) -> None:
        g = FakeAnn(weekly=1500, sanity=200)
        res = make(g).run()
        self.assertEqual(g.runs, 1)
        self.assertEqual(res.reason, "weekly 1800 reached")

    def test_card_toggle_turned_on(self) -> None:
        g = FakeAnn(card_on=False, sanity=30)
        res = make(g).run()
        self.assertEqual(g.runs, 1)
        self.assertEqual(g.unknown_taps, [])

    def test_no_full_delegation_goes_to_human(self) -> None:
        g = FakeAnn(offered=False)
        res = make(g).run()
        self.assertEqual(res.status, "needs_human")
        self.assertEqual(g.runs, 0)
        self.assertEqual(g.screen, "home")

    def test_cards_run_out(self) -> None:
        g = FakeAnn(cards=2, sanity=200)
        res = make(g).run()
        self.assertEqual(g.runs, 2)
        self.assertEqual(res.status, "needs_human")

    def test_selects_contract_from_longterm(self) -> None:
        g = FakeAnn(selected="longterm", sanity=30)
        res = make(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(g.runs, 1)

    def test_no_todo_skips(self) -> None:
        g = FakeAnn(todo=False)
        res = make(g).run()
        self.assertEqual(res.status, "skipped")
        self.assertEqual(g.runs, 0)

    def test_contract_border_helper(self) -> None:
        bgr = np.full((REF_H, REF_W, 3), 60, dtype=np.uint8)
        self.assertFalse(contract_selected(bgr))
        x0, y0, x1, y1 = CONTRACT_BORDER
        bgr[y0:y1, x0:x1] = (0, 0, 230)
        self.assertTrue(contract_selected(bgr))


if __name__ == "__main__":
    unittest.main()
