"""Offline tests for daily_base.py: parsing, matching helpers and the full flow
against a fake base (frames are built from the real UI templates)."""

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
import daily_base as dbm
from daily_base import TAP, DailyBase, drone_target, find_all, parse_count, parse_fraction, parse_numerator
from daily_farm import ScreenDetector

DET = ScreenDetector()
BAR_TPL = {p.stem: read_image(p) for p in sorted((dbm.TEMPLATE_DIR / "base_bar").glob("*.png"))}
TILE_TPL = {n: read_image(dbm.TEMPLATE_DIR / f"{n}.png") for n in ("tile_trade", "tile_factory", "tile_reception")}
TILE_POS = {"tile_trade": [(207, 384)], "tile_factory": [(397, 384), (208, 573), (397, 573)], "tile_reception": [(1241, 288)]}
DRONE_BUTTON = (734, 617)


def canvas() -> np.ndarray:
    return np.full((dbm.REF_H, dbm.REF_W, 3), 60, dtype=np.uint8)


def paste_box(bgr: np.ndarray, name: str) -> None:
    x0, y0, x1, y1 = DET.boxes[name]
    bgr[y0:y1, x0:x1] = DET.templates[name]


def paste_at(bgr: np.ndarray, tpl: np.ndarray, cx: int, cy: int) -> None:
    h, w = tpl.shape[:2]
    bgr[cy - h // 2 : cy - h // 2 + h, cx - w // 2 : cx - w // 2 + w] = tpl


def near(xy: tuple[int, int], target: tuple[int, int], tol: int = 25) -> bool:
    return abs(xy[0] - target[0]) <= tol and abs(xy[1] - target[1]) <= tol


class TestHelpers(unittest.TestCase):
    def test_parse(self) -> None:
        self.assertEqual(parse_fraction("18 の / 25 の"), (180, 250))  # slashed zero read as の
        self.assertEqual(parse_fraction("自有库9/10"), (9, 10))
        self.assertIsNone(parse_fraction("249 / 25"))  # numerator > cap: misread cap
        self.assertEqual(parse_numerator("249 / 25"), 249)
        self.assertEqual(parse_numerator("18 の / 25 の"), 180)
        self.assertIsNone(parse_numerator("249"))
        self.assertEqual(parse_count("98の"), 980)
        self.assertIsNone(parse_count(""))

    def test_drone_target(self) -> None:
        self.assertEqual(drone_target(980), "trade")
        self.assertEqual(drone_target(500), "trade")
        self.assertEqual(drone_target(499), "factory")
        self.assertIsNone(drone_target(None))

    def test_find_all_dedupes(self) -> None:
        bgr = canvas()
        for cx, cy in TILE_POS["tile_factory"]:
            paste_at(bgr, TILE_TPL["tile_factory"], cx, cy)
        hits = find_all(bgr, TILE_TPL["tile_factory"], (0, 90, 1600, 830), 0.85)
        self.assertEqual(sorted((x, y) for _, x, y in hits), sorted(TILE_POS["tile_factory"]))


class FakeBase:
    """State machine of the screens daily_base walks through."""

    def __init__(self, gold: int = 980, drones: int = 180, orders: int = 2, gold_factory: int | None = 1,
                 clues: int = 10, dupes: int = 1, daily: bool = True, screen: str = "home",
                 board_missing: int = 0, board_fillable: int = 0, exchange: bool = False,
                 bar: Sequence[str] = ("collect_products", "deliver_orders", "collect_materials", "rotate_queue", "mastery")):
        self.gold, self.drones, self.orders, self.gold_factory = gold, drones, orders, gold_factory
        self.clues, self.dupes, self.daily = clues, dupes, daily
        # board: slots still empty, how many of them held clues can fill; exchange already running
        self.board_missing, self.board_fillable, self.exchange = board_missing, board_fillable, exchange
        self.screen = screen
        self.bar = list(bar)
        self.zoomed = False
        self.factory_sel = 0
        self.clue_selected = False
        self.dialog_from = ""
        self.dialog_max = False
        self.received = False
        self.prev = ""
        self.taps: list[tuple[str, tuple[int, int]]] = []
        self.unknown_taps: list[tuple[int, int]] = []
        self.swallow: dict[str, int] = {}  # screen -> taps lost to the network overlay

    # backend ------------------------------------------------------------
    def capture_full(self) -> np.ndarray:
        return cv2.cvtColor(self.render(), cv2.COLOR_BGR2RGB)

    def render(self) -> np.ndarray:
        s, bgr = self.screen, canvas()
        if s == "home":
            paste_box(bgr, "home")
        elif s == "warehouse":
            paste_box(bgr, "warehouse")
            paste_box(bgr, "pure_gold_icon")
        elif s in ("base", "bar"):
            if s == "base":
                paste_box(bgr, "base")
            if self.zoomed:
                for n, poss in TILE_POS.items():
                    for cx, cy in poss:
                        paste_at(bgr, TILE_TPL[n], cx, cy)
            if s == "bar":
                paste_box(bgr, "todo_bar")
                for i, name in enumerate(self.bar):
                    paste_at(bgr, BAR_TPL[name], 316 + 200 * i, 868)
        elif s == "item_dialog":
            paste_box(bgr, "item_dialog")
        elif s == "trade_room":
            paste_box(bgr, "trade_post")
        elif s == "trade_orders":
            paste_box(bgr, "trade_post")
            paste_box(bgr, "trade_orders")
            if self.orders < 10:
                paste_at(bgr, DET.templates["drone_assist"], *DRONE_BUTTON)
        elif s == "drone_dialog":
            paste_box(bgr, "drone_dialog")
        elif s == "factory_detail":
            paste_box(bgr, "factory_detail")
            if self.factory_sel == self.gold_factory:
                paste_box(bgr, "gold_product")
        elif s == "clue_board":
            paste_box(bgr, "clue_board")
            if self.board_fillable:
                x0, y0, x1, y1 = dbm.CLUE_QUICK_PLACE_BUTTON
                bgr[y0:y1, x0:x1] = (0, 110, 255)  # BGR orange
            x0, y0, x1, y1 = dbm.CLUE_UNLOCK_BUTTON
            bgr[y0:y1, x0:x1] = 225 if self.board_missing == 0 and not self.exchange else 143
            if self.exchange:  # orange "线索交流开启中" line across the button area
                bgr[y0 + 20:y0 + 32, x0:x1] = (0, 110, 255)
        elif s == "reception_exchange":
            paste_box(bgr, "clue_exchange")
        elif s == "clue_give":
            paste_box(bgr, "clue_give")
        elif s == "clue_receive":
            paste_box(bgr, "clue_receive")
        elif s == "clue_daily":
            paste_box(bgr, "clue_daily")
            if self.daily:
                x0, y0, x1, y1 = dbm.CLUE_DAILY_BUTTON
                bgr[y0:y1, x0:x1] = (200, 120, 20)  # BGR blue
        elif s == "quicknav":
            paste_box(bgr, "quicknav")
        elif s == "leave_base":
            paste_box(bgr, "leave_base")
        # factory_room / reception_room / warehouse_loading / restore: nothing recognisable
        return bgr

    def ocr_text(self) -> str:
        if self.screen == "warehouse":
            return str(self.gold) if self.gold is not None else ""
        if self.screen in ("trade_orders", "factory_detail"):
            return f"{self.drones}/250"
        if self.screen == "clue_give":
            return f"自有库{self.clues}/10"
        return ""

    def click_rel(self, rx: float, ry: float) -> None:
        xy = (round(rx * dbm.REF_W), round(ry * dbm.REF_H))
        s = self.screen
        self.taps.append((s, xy))
        if self.swallow.get(s, 0) > 0:
            self.swallow[s] -= 1
            return
        if near(xy, TAP["nav_home_button"]) and s not in ("home", "warehouse", "quicknav", "leave_base", "restore", "warehouse_loading"):
            self.prev, self.screen = s, "quicknav"
            return
        handler = getattr(self, f"on_{s}", None)
        if handler is None:
            self.unknown_taps.append(xy)
            return
        handler(xy)

    # transitions ----------------------------------------------------------
    def on_home(self, xy):
        if near(xy, TAP["home_warehouse"]):
            self.screen = "warehouse_loading"
        elif near(xy, TAP["home_base"]):
            self.screen = "base"

    def on_warehouse_loading(self, xy):
        if near(xy, TAP["warehouse_all_tab"]):
            self.screen = "warehouse"

    def on_warehouse(self, xy):
        if near(xy, TAP["back"]):
            self.screen = "home"

    def on_base(self, xy):
        if near(xy, TAP["bell"]):
            self.screen = "bar"
            self.zoomed = True
        elif self.zoomed:
            for n, room in (("tile_trade", "trade_room"), ("tile_factory", "factory_room"), ("tile_reception", "reception_room")):
                if any(near(xy, p) for p in TILE_POS[n]):
                    self.screen = room

    def on_bar(self, xy):
        if near(xy, TAP["bar_blank"]):
            self.screen = "base"
            return
        for i, name in enumerate(list(self.bar)):
            if near(xy, (316 + 200 * i, 868), 40):
                self.bar.remove(name)
                if name == "collect_materials":
                    self.screen = "item_dialog"
                elif name == "rotate_queue":
                    self.bar.insert(i, "rest")
                return

    def on_item_dialog(self, xy):
        if near(xy, TAP["item_dialog_ok"]):
            self.screen = "bar"

    def on_trade_room(self, xy):
        if near(xy, TAP["room_panel_trade"]):
            self.screen = "trade_orders"
        elif near(xy, TAP["back"]):
            self.screen = "base"

    def on_trade_orders(self, xy):
        if near(xy, DRONE_BUTTON, 40) and self.orders < 10:
            self.dialog_from, self.dialog_max, self.screen = "trade_orders", False, "drone_dialog"
        elif near(xy, TAP["back"]):
            self.screen = "trade_room"

    def on_drone_dialog(self, xy):
        if near(xy, TAP["drone_max"]):
            self.dialog_max = True
        elif near(xy, TAP["drone_confirm"]):
            if self.dialog_max:
                used = min(70, self.drones) if self.dialog_from == "trade_orders" else self.drones
                self.drones -= used
                if used and "deliver_orders" not in self.bar:  # drones finish orders / products at once
                    self.bar.insert(0, "deliver_orders" if self.dialog_from == "trade_orders" else "collect_products")
                if self.dialog_from == "trade_orders" and used == 70:
                    self.orders += 1
            self.screen = self.dialog_from

    def on_factory_room(self, xy):
        if near(xy, TAP["room_panel_factory"]):
            self.screen, self.factory_sel = "factory_detail", 0
        elif near(xy, TAP["back"]):
            self.screen = "base"

    def on_factory_detail(self, xy):
        if near(xy, TAP["factory_drone"]):
            self.dialog_from, self.dialog_max, self.screen = "factory_detail", False, "drone_dialog"
        elif near(xy, TAP["back"]):
            self.screen = "factory_room"
        elif abs(xy[0] - dbm.FACTORY_LIST_X) < 60:
            self.factory_sel = round((xy[1] - dbm.FACTORY_LIST_Y0) / dbm.FACTORY_LIST_DY)

    def on_reception_room(self, xy):
        if near(xy, TAP["room_panel_clue"]):
            self.screen = "clue_board"
        elif near(xy, TAP["back"]):
            self.screen = "base"

    def on_reception_exchange(self, xy):
        self.on_reception_room(xy)

    def on_clue_board(self, xy):
        if near(xy, TAP["clue_quick_place"]) and self.board_fillable:
            self.board_missing -= self.board_fillable
            self.clues -= self.board_fillable
            self.board_fillable = 0
            return
        if near(xy, TAP["clue_unlock"], 60) and self.board_missing == 0 and not self.exchange:
            self.exchange = True
            self.screen = "reception_exchange"
            return
        for key, scr in (("clue_give_open", "clue_give"), ("clue_receive_open", "clue_receive"), ("clue_daily_open", "clue_daily")):
            if near(xy, TAP[key]):
                self.screen = scr
                return
        if near(xy, TAP["back"]):
            self.screen = "reception_room"

    def on_clue_give(self, xy):
        if near(xy, TAP["clue_quick_send"]):
            if self.dupes:
                self.dupes -= 1
                self.clues -= 1
        elif near(xy, TAP["clue_first_held"]):
            self.clue_selected = self.clues > 0
        elif abs(xy[0] - 1500) < 40 and xy[1] > 120:
            if self.clue_selected:
                self.clues -= 1
                self.clue_selected = False
        elif near(xy, TAP["clue_give_close"]):
            self.screen = "clue_board"

    def on_clue_receive(self, xy):
        if near(xy, TAP["clue_receive_all"]):
            self.received = True
        elif near(xy, TAP["back"]):
            self.screen = "reception_room"

    def on_clue_daily(self, xy):
        if near(xy, TAP["clue_daily_claim"]) and self.daily:
            self.daily = False
            self.clues += 1
            self.screen = "clue_board"
        elif near(xy, TAP["clue_daily_close"]):
            self.screen = "clue_board"

    def on_quicknav(self, xy):
        if near(xy, TAP["nav_home_item"]):
            self.screen = "leave_base"

    def on_leave_base(self, xy):
        if near(xy, TAP["leave_confirm"]):
            self.screen = "home"


class FakeOcr:
    def __init__(self, game: FakeBase) -> None:
        self.game = game

    def read(self, images):
        return [self.game.ocr_text()] * len(images)


def make(game: FakeBase) -> DailyBase:
    t = [0.0]

    def sleep(s: float) -> None:
        t[0] += s

    return DailyBase(game, FakeOcr(game), DET, save_dir=None, sleep=sleep, clock=lambda: t[0], poll_s=0.5)


class TestFlow(unittest.TestCase):
    def test_fatigue_alone_reports_attention_without_tapping_pointer(self) -> None:
        g = FakeBase(screen="base", bar=["fatigue"])
        r = make(g).run(drones=False, clues=False, leave=False)
        self.assertEqual(r.status, "needs_attention")
        self.assertEqual(r.pointers_left, ["fatigue"])
        self.assertEqual([s for s, _ in g.taps], ["base"])

    def test_delayed_rotation_and_sliding_rest(self) -> None:
        g = FakeBase(screen="base", bar=["rotate_queue", "fatigue"])
        render = g.render
        pending = iter(["header", "header", "ready", "ready"])
        rotating = iter(["overlay"] * 7 + ["sliding"])

        def delayed():
            if g.screen == "bar":
                if "rotate_queue" in g.bar and next(pending, "") == "header":
                    bgr = canvas()
                    paste_box(bgr, "todo_bar")
                    return bgr
                if "rest" in g.bar:
                    state = next(rotating, "")
                    if state == "overlay":
                        return canvas()
                    if state == "sliding":
                        g.bar.remove("fatigue")
                        bgr = canvas()
                        paste_box(bgr, "todo_bar")
                        paste_at(bgr, BAR_TPL["rest"], 536, 868)
                        return bgr
            return render()

        g.render = delayed
        r = make(g).run(drones=False, clues=False, leave=False)
        self.assertEqual(r.shift_done, ["rotate_queue", "rest"])
        self.assertEqual(r.pointers_left, [])
        self.assertEqual([xy for s, xy in g.taps if s == "bar"], [(316, 868)] * 2)

    def test_ignored_rotation_is_not_success_or_repeated(self) -> None:
        g = FakeBase(screen="base", bar=["rotate_queue", "fatigue"])
        g.swallow = {"bar": 1}
        r = make(g).run()
        self.assertEqual(r.status, "needs_attention")
        self.assertEqual(r.shift_done, [])
        self.assertEqual([s for s, _ in g.taps], ["base", "bar"])

    def test_rest_closes_bar_and_removes_bell(self) -> None:
        g = FakeBase(screen="base", bar=["rest"])
        render = g.render

        def closed():
            if not g.bar:
                bgr = canvas()
                bgr[110:190, 30:290] = (147, 116, 46)
                paste_at(bgr, TILE_TPL["tile_factory"], 397, 384)
                return bgr
            return render()

        g.render = closed
        r = make(g).run(drones=False, clues=False, leave=False)
        self.assertEqual(r.status, "ok", r.reason)
        self.assertEqual(r.shift_done, ["rest"])
        self.assertEqual([s for s, _ in g.taps], ["base", "bar"])

    def test_late_shift_after_drones_respects_skip(self) -> None:
        for shift in (True, False):
            g = FakeBase(screen="base", bar=["deliver_orders", "rotate_queue"])
            runner = make(g)
            runner.do_bar(shift, after_drones=True)
            self.assertEqual(runner.result.shift_done, ["rotate_queue", "rest"] if shift else [])
            self.assertEqual(runner.result.bar_collected_after_drones, ["deliver_orders"])
            self.assertEqual(g.screen, "base")

    def test_trade_tile_first_tap_lost(self) -> None:
        g = FakeBase(screen="base", drones=70, orders=2)
        g.zoomed = True
        g.swallow = {"base": 1}
        runner = make(g)
        runner.drones_trade(TILE_POS["tile_trade"][0])
        self.assertEqual(runner.result.trade_assists, 1)
        self.assertEqual(g.unknown_taps, [])

    def test_full_run_trade(self) -> None:
        g = FakeBase(gold=980, drones=180, orders=2)
        r = make(g).run()
        self.assertEqual(r.status, "ok", r.reason)
        self.assertEqual((r.gold, r.drone_target), (980, "trade"))
        self.assertEqual(r.trade_assists, 3)  # 70 + 70 + 40
        self.assertEqual((r.drones_before, r.drones_after, g.drones), (180, 0, 0))
        self.assertEqual(r.bar_collected, ["collect_products", "deliver_orders", "collect_materials"])
        self.assertEqual(r.bar_collected_after_drones, ["deliver_orders"])
        self.assertNotIn("deliver_orders", g.bar)
        self.assertEqual(r.shift_done, ["rotate_queue", "rest"])
        self.assertIn("mastery", r.pointers_left)
        self.assertTrue(any("专精" in n for n in r.notes))
        self.assertEqual(g.screen, "home")
        self.assertEqual(g.unknown_taps, [])

    def test_trade_stops_when_orders_full(self) -> None:
        g = FakeBase(drones=250, orders=8)
        r = make(g).run(clues=False)
        self.assertEqual(r.status, "ok", r.reason)
        self.assertEqual(r.trade_assists, 2)
        self.assertEqual((g.orders, g.drones), (10, 110))

    def test_factory_when_gold_low(self) -> None:
        g = FakeBase(gold=300, drones=180, gold_factory=1)
        r = make(g).run(clues=False)
        self.assertEqual(r.status, "ok", r.reason)
        self.assertEqual(r.drone_target, "factory")
        self.assertTrue(r.factory_assisted)
        self.assertEqual(r.bar_collected_after_drones, ["collect_products"])
        self.assertEqual(g.drones, 0)
        self.assertEqual(g.orders, 2)  # trade post untouched

    def test_no_gold_factory(self) -> None:
        g = FakeBase(gold=300, gold_factory=None)
        r = make(g).run(clues=False)
        self.assertEqual(r.status, "ok", r.reason)
        self.assertFalse(r.factory_assisted)
        self.assertEqual(g.drones, 180)
        self.assertTrue(any("赤金" in n for n in r.notes))

    def test_gold_unreadable_skips_drones(self) -> None:
        g = FakeBase(gold=None)
        r = make(g).run(clues=False)
        self.assertEqual(r.status, "ok", r.reason)
        self.assertIsNone(r.drone_target)
        self.assertEqual((g.drones, g.orders), (180, 2))
        self.assertEqual(r.bar_collected_after_drones, [])

    def test_clues(self) -> None:
        g = FakeBase(clues=10, dupes=1, daily=True)
        r = make(g).run(drones=False)
        self.assertEqual(r.status, "ok", r.reason)
        self.assertEqual(r.clues_quick_sent, 1)
        self.assertEqual(r.clues_manual_sent, 4)  # 10 - 1 dupe + 1 daily = 10 -> 6
        self.assertEqual(r.clue_count_end, dbm.CLUE_KEEP)
        self.assertTrue(g.received)
        self.assertEqual(r.daily_clue, "claimed")
        self.assertEqual(g.clues, 6)
        self.assertEqual(r.clue_exchange, "started")  # empty board in the fake = 7/7
        self.assertEqual(g.unknown_taps, [])

    def test_board_filled_then_unlocked_before_sending(self) -> None:
        g = FakeBase(clues=8, dupes=0, daily=False, board_missing=1, board_fillable=1)
        runner = make(g)
        r = runner.run(drones=False)
        self.assertEqual(r.status, "ok", r.reason)
        self.assertTrue(r.clues_placed)
        self.assertEqual(r.clue_exchange, "started")
        self.assertTrue(g.exchange)
        order = [l for l in runner.log if l.startswith(("tap clue_quick_place", "tap clue_unlock", "tap friend_send"))]
        self.assertEqual(order[:2], ["tap clue_quick_place (1490,818)", "tap clue_unlock (850,813)"])
        self.assertEqual(r.clue_count_end, dbm.CLUE_KEEP)  # 8 - 1 placed = 7 -> 6
        self.assertEqual(g.unknown_taps, [])

    def test_board_not_full_is_not_unlocked(self) -> None:
        g = FakeBase(clues=5, dupes=0, daily=False, board_missing=2, board_fillable=1)
        runner = make(g)
        r = runner.run(drones=False)
        self.assertEqual(r.status, "ok", r.reason)
        self.assertTrue(r.clues_placed)
        self.assertEqual(r.clue_exchange, "not_ready")
        self.assertFalse(g.exchange)
        self.assertFalse(any(l.startswith("tap clue_unlock") for l in runner.log))

    def test_exchange_already_running(self) -> None:
        g = FakeBase(clues=5, dupes=0, daily=False, exchange=True)
        r = make(g).run(drones=False)
        self.assertEqual(r.status, "ok", r.reason)
        self.assertEqual(r.clue_exchange, "running")

    def test_daily_already_claimed(self) -> None:
        g = FakeBase(clues=4, dupes=0, daily=False)
        r = make(g).run(drones=False)
        self.assertEqual(r.status, "ok", r.reason)
        self.assertEqual((r.clues_quick_sent, r.clues_manual_sent), (0, 0))
        self.assertEqual(r.daily_clue, "nothing_to_claim")
        self.assertEqual(g.clues, 4)

    def test_skip_shift(self) -> None:
        g = FakeBase()
        r = make(g).run(drones=False, clues=False, shift=False)
        self.assertEqual(r.status, "ok", r.reason)
        self.assertEqual(r.shift_done, [])
        self.assertIn("rotate_queue", g.bar)

    def test_swallowed_tap_is_retried(self) -> None:
        g = FakeBase(clues=8, dupes=0)
        g.swallow = {"clue_board": 1}
        runner = make(g)
        r = runner.run(drones=False)
        self.assertEqual(r.status, "ok", r.reason)
        self.assertTrue(any(l.startswith("retry clue_give_open") for l in runner.log))  # first board tap
        self.assertEqual(r.clue_count_end, dbm.CLUE_KEEP)

    def test_unknown_start_screen(self) -> None:
        g = FakeBase(screen="restore")
        r = make(g).run()
        self.assertEqual(r.status, "needs_attention")
        self.assertEqual(g.taps, [])

    def test_unknown_screen_mid_run_stops(self) -> None:
        g = FakeBase()
        runner = make(g)
        orig = g.on_trade_room

        def broken(xy):
            orig(xy)
            if g.screen == "trade_orders":
                g.screen = "restore"  # something unexpected pops up

        g.on_trade_room = broken
        r = runner.run()
        self.assertEqual(r.status, "needs_attention")
        self.assertEqual(g.unknown_taps, [])
        self.assertEqual(g.taps[-1][0], "trade_room")  # nothing tapped after the popup


if __name__ == "__main__":
    unittest.main()
