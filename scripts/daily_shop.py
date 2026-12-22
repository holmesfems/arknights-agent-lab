"""Daily credit shop (信用交易所) for the MuMu CN client (1600x900).

1. 采购中心 -> 信用交易所 tab (only this tab: the store top page sells paid packs).
2. 收取信用 if it is offered.
3. Buy the 10 cells left-to-right, top-to-bottom, skipping sold-out ones. A cell is
   bought only if its dialog shows the credit (F) coin price. The first purchase that
   fails (信用不足: the dialog stays open) ends the run.

Unknown screens -> stop (exit 2) with a screenshot.

Usage:
  python scripts/daily_shop.py
  python scripts/daily_shop.py --claim-only
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from cv_files import read_image
from daily_base import ScreenRunner, find_all  # noqa: E402
from daily_farm import TEMPLATE_DIR, NeedsAttention, ScreenDetector, WinOcr, load_cfg  # noqa: E402

TAP = {
    "home_store": (1050, 610),
    "credit_tab": (1480, 133),
    "claim": (1275, 50),
    "item_dialog_ok": (800, 800),
    "buy": (1148, 725),
    "close_dialog": (800, 150),
    "back": (55, 48),
}
CELL_X = (167, 483, 800, 1116, 1432)
CELL_Y = (330, 650)
CELL_DX, CELL_DY = 316.25, 320  # shop_sold offsets from the first cell


@dataclass
class ShopResult:
    status: str = "ok"
    reason: str = ""
    claimed: bool = False
    bought: list[int] = field(default_factory=list)  # cell numbers 1..10
    sold_out: list[int] = field(default_factory=list)
    stopped_at: int | None = None  # cell that could not be afforded
    notes: list[str] = field(default_factory=list)
    screenshots: list[str] = field(default_factory=list)


class DailyShop(ScreenRunner):
    TAP = TAP

    def __init__(self, be: Any, ocr: Any, detector: ScreenDetector, save_dir: Path | None = None,
                 template_dir: Path = TEMPLATE_DIR, **kw: Any) -> None:
        super().__init__(be, ocr, detector, save_dir, **kw)
        meta = json.loads((template_dir / "templates.json").read_text(encoding="utf-8"))
        self.sold_box = meta["search"]["shop_sold"]
        self.sold_tpl = read_image(template_dir / "shop_sold.png")
        self.result = ShopResult()

    def sold_out(self, bgr: np.ndarray, k: int) -> bool:
        col, row = k % 5, k // 5
        dx, dy = round(col * CELL_DX), row * CELL_DY
        x0, y0, x1, y1 = self.sold_box
        return bool(find_all(bgr, self.sold_tpl, (x0 + dx - 20, y0 + dy - 20, x1 + dx + 20, y1 + dy + 20), 0.85))

    def open_shop(self) -> None:
        scr, _ = self.wait_seen(["home", "shop_tab_credit", "shop_credit"], 10)
        if scr == "home":
            self.sleep(1.0)
            scr, _ = self.tap_expect("home_store", ["shop_tab_credit", "shop_credit"], "home", timeout_s=10)
        if scr == "shop_tab_credit":
            self.tap_expect("credit_tab", ["shop_credit"], "shop_tab_credit", timeout_s=8)
        self.sleep(1.0)

    def claim(self) -> None:
        bgr = self.frame()
        if not self.seen(bgr, "shop_claim"):
            return
        name, _ = self.tap_expect("claim", ["item_dialog"], "shop_credit", optional=True)
        if name:
            self.sleep(0.5)
            self.tap_expect("item_dialog_ok", ["shop_credit"], "item_dialog")
            self.result.claimed = True
        else:
            self.result.notes.append("收取信用 showed no reward dialog")
        self.sleep(0.8)

    def buy_all(self) -> None:
        r = self.result
        for k in range(10):
            bgr = self.frame()
            if not self.seen(bgr, "shop_credit"):
                self.snapshot(bgr, f"cell{k + 1}_not_shop")
                raise NeedsAttention(f"cell {k + 1}: not on the credit shop")
            if self.sold_out(bgr, k):
                r.sold_out.append(k + 1)
                continue
            name, bgr = self.tap_expect(f"cell_{k + 1}", ["shop_buy"], "shop_credit",
                                        xy=(CELL_X[k % 5], CELL_Y[k // 5]), optional=True)
            if not name:
                self.snapshot(bgr, f"cell{k + 1}_no_dialog")
                raise NeedsAttention(f"cell {k + 1}: buy dialog did not open")
            if not self.seen(bgr, "shop_coin"):  # not a credit price: never buy
                self.snapshot(bgr, f"cell{k + 1}_not_credit")
                self.tap("close_dialog")
                self.wait_seen(["shop_credit"], 6)
                raise NeedsAttention(f"cell {k + 1}: price is not in credits")
            self.tap("buy")
            name, bgr = self.wait_seen(["item_dialog"], 4, optional=True)
            if not name:
                if self.seen(bgr, "shop_buy"):  # 信用不足: dialog stays open
                    r.stopped_at = k + 1
                    self.tap("close_dialog")
                    self.wait_seen(["shop_credit"], 6)
                    return
                self.snapshot(bgr, f"cell{k + 1}_after_buy")
                raise NeedsAttention(f"cell {k + 1}: unexpected screen after buying")
            self.sleep(0.5)
            self.tap_expect("item_dialog_ok", ["shop_credit"], "item_dialog")
            r.bought.append(k + 1)
            self.sleep(0.8)

    def run(self, buy: bool = True, go_home: bool = True) -> ShopResult:
        r = self.result
        try:
            self.open_shop()
            self.claim()
            if buy:
                self.buy_all()
            if go_home:
                self.tap("back")
                self.wait_seen(["home"], 10)
        except NeedsAttention as e:
            r.status, r.reason = "needs_attention", str(e)
        return r


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--profile", default="knowledge/profiles/mumu-cn.json")
    p.add_argument("--claim-only", action="store_true", help="Claim credits, buy nothing")
    p.add_argument("--stay", action="store_true", help="Stay in the shop at the end")
    p.add_argument("--save-dir", default=None)
    args = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from ak_backend import open_backend

    save_dir = Path(args.save_dir) if args.save_dir else Path("tmp") / "daily_shop" / time.strftime("%Y%m%d_%H%M%S")
    try:
        with open_backend(load_cfg(args.profile)) as be:
            runner = DailyShop(be, WinOcr(), ScreenDetector(), save_dir=save_dir)
            res = runner.run(buy=not args.claim_only, go_home=not args.stay)
        out = dict(res.__dict__)
        out["log"] = runner.log
        print(json.dumps(out, ensure_ascii=False, indent=1))
        code = 0 if res.status == "ok" else 2
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"status": "error", "reason": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        code = 1
    sys.exit(code)


if __name__ == "__main__":
    main()
