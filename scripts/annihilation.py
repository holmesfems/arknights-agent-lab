"""Weekly annihilation (剿灭作战) with 全权委托 for the MuMu CN client (1600x900).

User policy: only the current contract (当期委托), only with 全权委托 (one
常态事务代理卡 + 25 sanity per run, no battle). Repeat until the weekly 1800 合成玉,
the cards or the sanity run out. A new contract that has not been cleared by hand
(no 全权委托 offered) is left for the human.

Flow: home -> 理智 panel (terminal) -> TO-DO 合成玉 card -> current contract ->
全权委托 on -> 开始行动 -> "确认使用1张常态事务代理卡" ✓ -> result -> repeat -> home.

Note: a run makes the terminal's 前往上一次作战 point to the annihilation map.

Usage:
  python scripts/annihilation.py
  python scripts/annihilation.py --max-runs 1
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import cv2
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import re

from daily_base import ScreenRunner, normalize_digits  # noqa: E402
from daily_farm import NeedsAttention, ScreenDetector, WinOcr, load_cfg, ocr_crop, parse_sanity, vote  # noqa: E402

WEEKLY_CAP = 1800
SANITY_PER_RUN = 25
MAX_RUNS = 8

TAP = {
    "home_sanity_panel": (1100, 240),
    "todo_annihilation": (1400, 180),
    "card_toggle": (1190, 740),
    "start": (1425, 815),
    "confirm": (1423, 822),
    "result_continue": (1300, 800),
    "back": (55, 48),
    "quick_switch": (1490, 860),
    "list_contract": (1230, 145),
    "nav_home_button": (335, 47),
    "nav_home_item": (115, 300),
}
OCR = {
    "weekly": [((135, 812, 320, 868), 2, False), ((135, 812, 320, 868), 2, True), ((135, 812, 320, 868), 3, True),
               ((130, 808, 330, 870), 3, False)],
    "sanity": [((1400, 20, 1590, 80), 2, False), ((1400, 20, 1590, 80), 2, True)],
}
CONTRACT_BORDER = (36, 104, 444, 110)  # red frame of the selected map card (top card = current contract)


def parse_weekly(text: str) -> int | None:
    """'370 / 18..' -> 370 (the cap is often garbled; the number before '/' counts)."""
    m = re.search(r"(\d{1,4})/", normalize_digits(text))
    return int(m.group(1)) if m else None


def contract_selected(bgr: np.ndarray) -> bool:
    x0, y0, x1, y1 = CONTRACT_BORDER
    reg = bgr[y0:y1, x0:x1].astype(int)
    return float(((reg[..., 2] > 180) & (reg[..., 1] < 60)).mean()) > 0.4


@dataclass
class AnnihilationResult:
    status: str = "ok"  # ok | skipped | needs_human | needs_attention
    reason: str = ""
    runs: int = 0
    weekly_start: int | None = None
    weekly_end: int | None = None
    sanity_end: int | None = None
    notes: list[str] = field(default_factory=list)
    screenshots: list[str] = field(default_factory=list)


class Annihilation(ScreenRunner):
    TAP = TAP

    def __init__(self, be: Any, ocr: Any, detector: ScreenDetector, save_dir: Path | None = None, **kw: Any) -> None:
        super().__init__(be, ocr, detector, save_dir, **kw)
        self.result = AnnihilationResult()

    def read(self, bgr: np.ndarray) -> tuple[int | None, int | None]:
        imgs, keys = [], []
        for k, variants in OCR.items():
            for box, s, bw in variants:
                imgs.append(ocr_crop(bgr, box, s, bw))
                keys.append(k)
        texts = self.ocr.read(imgs)
        weekly = vote([parse_weekly(t) for t, k in zip(texts, keys) if k == "weekly"], 2)
        san = vote([(parse_sanity(t) or (None,))[0] for t, k in zip(texts, keys) if k == "sanity"], 1)
        if weekly is not None and weekly > WEEKLY_CAP:
            weekly = None
        return weekly, san

    def go_home(self) -> None:
        self.tap("nav_home_button")
        self.wait_seen(["quicknav"], 10)
        self.tap("nav_home_item")
        self.wait_seen(["home"], 20)

    def enter(self) -> bool:
        """Home/terminal -> annihilation screen. False if the terminal offers no annihilation."""
        scr, bgr = self.wait_seen(["home", "terminal", "ann_weekly"], 10)
        if scr == "home":
            self.sleep(1.0)
            scr, bgr = self.tap_expect("home_sanity_panel", ["terminal"], "home", timeout_s=15)
        if scr == "terminal":
            self.sleep(1.0)
            if not self.seen(self.frame(), "term_ann_todo"):
                return False
            self.tap_expect("todo_annihilation", ["ann_weekly"], "terminal", timeout_s=15)
        self.sleep(2.0)
        return True

    def select_contract(self) -> None:
        bgr = self.frame()
        if contract_selected(bgr):
            return
        if not self.seen(bgr, "ann_quick_switch"):
            self.tap("back")  # a map is selected: deselect it (the 快速切换 button appears)
            self.sleep(1.5)
        self.tap_expect("quick_switch", ["ann_list"], "ann_quick_switch")
        self.sleep(0.8)
        self.tap("list_contract")
        self.sleep(2.5)
        bgr = self.frame()
        if not contract_selected(bgr):
            self.snapshot(bgr, "contract_not_selected")
            raise NeedsAttention("could not select the current contract (当期委托)")

    def card_mode(self) -> bool:
        bgr = self.frame()
        if self.seen(bgr, "ann_card_on"):
            return True
        if self.seen(bgr, "ann_card_off"):
            self.tap("card_toggle")
            self.sleep(1.0)
            return self.seen(self.frame(), "ann_card_on")
        return False

    def one_run(self) -> None:
        self.tap_expect("start", ["ann_confirm"], "ann_weekly", timeout_s=6)
        bgr = self.frame()
        if not self.seen(bgr, "ann_confirm_text"):  # not the "use 1 常态事务代理卡" confirmation: never confirm
            self.snapshot(bgr, "confirm_unexpected")
            raise NeedsAttention("annihilation confirm dialog is not the proxy-card confirmation")
        self.tap("confirm")
        self.wait_seen(["result"], 40)
        self.sleep(3.0)
        self.snapshot(self.frame(), f"result_{self.result.runs + 1}")
        for _ in range(6):
            self.tap("result_continue")
            name, _ = self.wait_seen(["ann_weekly"], 10, optional=True)
            if name:
                break
        else:
            raise NeedsAttention("did not return to the annihilation screen after the result")
        self.result.runs += 1
        self.sleep(1.5)

    def run(self, max_runs: int = MAX_RUNS, go_home: bool = True) -> AnnihilationResult:
        r = self.result
        try:
            if not self.enter():
                r.status, r.reason = "skipped", "no annihilation on the terminal TO-DO list"
            else:
                self.select_contract()
                while True:
                    weekly, san = self.read(self.frame())
                    r.weekly_start = weekly if r.weekly_start is None else r.weekly_start
                    r.weekly_end, r.sanity_end = weekly, san
                    if weekly is None or san is None:
                        raise NeedsAttention(f"unreadable weekly progress / sanity ({weekly}, {san})")
                    if weekly >= WEEKLY_CAP:
                        r.reason = "weekly 1800 reached"
                        break
                    if san < SANITY_PER_RUN:
                        r.reason = "sanity below one run"
                        break
                    if r.runs >= max_runs:
                        r.reason = "max runs reached"
                        break
                    if not self.card_mode():
                        self.snapshot(self.frame(), "no_full_delegation")
                        r.status = "needs_human"
                        r.reason = "全权委托 not offered (no proxy cards, or a new contract not yet cleared)"
                        break
                    self.one_run()
            if go_home:
                self.go_home()
        except NeedsAttention as e:
            r.status, r.reason = "needs_attention", str(e)
        return r


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--profile", default="knowledge/profiles/mumu-cn.json")
    p.add_argument("--max-runs", type=int, default=MAX_RUNS)
    p.add_argument("--stay", action="store_true")
    p.add_argument("--save-dir", default=None)
    args = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from ak_backend import open_backend

    save_dir = Path(args.save_dir) if args.save_dir else Path("tmp") / "annihilation" / time.strftime("%Y%m%d_%H%M%S")
    try:
        with open_backend(load_cfg(args.profile)) as be:
            runner = Annihilation(be, WinOcr(), ScreenDetector(), save_dir=save_dir)
            res = runner.run(max_runs=args.max_runs, go_home=not args.stay)
        out = dict(res.__dict__)
        out["log"] = runner.log
        print(json.dumps(out, ensure_ascii=False, indent=1))
        code = 0 if res.status in ("ok", "skipped") else 2
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"status": "error", "reason": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        code = 1
    sys.exit(code)


if __name__ == "__main__":
    main()
