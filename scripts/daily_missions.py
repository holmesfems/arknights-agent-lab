"""Daily mission rewards (任务) for the MuMu CN client (1600x900).

Home -> 任务 -> 日常任务 tab: 收集全部 -> ✓ -> 周常任务 tab: 收集全部 -> ✓ -> back home.
A tab without the 收集全部 banner has nothing to claim. Unknown screens -> stop (exit 2).

Usage:
  python scripts/daily_missions.py
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from daily_base import ScreenRunner  # noqa: E402
from daily_farm import NeedsAttention, ScreenDetector, load_cfg  # noqa: E402

TAP = {
    "home_missions": (990, 760),
    "tab_daily": (720, 45),
    "tab_weekly": (965, 45),
    "collect_all": (1395, 152),
    "item_dialog_ok": (800, 800),
    "back": (55, 48),
}
TABS = ("daily", "weekly")


@dataclass
class MissionResult:
    status: str = "ok"
    reason: str = ""
    claimed: dict[str, bool] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    screenshots: list[str] = field(default_factory=list)


class DailyMissions(ScreenRunner):
    TAP = TAP

    def __init__(self, be: Any, detector: ScreenDetector, save_dir: Path | None = None, **kw: Any) -> None:
        super().__init__(be, None, detector, save_dir, **kw)
        self.result = MissionResult()

    def open_missions(self) -> str:
        on = [f"mission_{t}_on" for t in TABS]
        scr, _ = self.wait_seen(["home", *on], 10)
        if scr == "home":
            self.sleep(1.0)
            scr, _ = self.tap_expect("home_missions", on, "home", timeout_s=8)
        return scr

    def claim_tab(self, tab: str, current: str) -> str:
        on = f"mission_{tab}_on"
        if current != on:
            self.tap_expect(f"tab_{tab}", [on], current)
        self.sleep(1.2)
        if not self.seen(self.frame(), "mission_collect"):
            self.result.claimed[tab] = False
            return on
        self.tap_expect("collect_all", ["item_dialog"], on, timeout_s=6)
        for _ in range(3):  # a second reward dialog can follow the first
            self.sleep(0.8)
            name, _ = self.tap_expect("item_dialog_ok", [on, "item_dialog"], "item_dialog")
            if name == on:
                break
            self.sleep(0.5)
        else:
            raise NeedsAttention(f"{tab}: reward dialogs did not end")
        self.result.claimed[tab] = True
        self.sleep(0.8)
        if self.seen(self.frame(), "mission_collect"):
            self.result.notes.append(f"{tab}: 收集全部 still shown after claiming")
        return on

    def run(self, go_home: bool = True) -> MissionResult:
        r = self.result
        try:
            cur = self.open_missions()
            for tab in TABS:
                cur = self.claim_tab(tab, cur)
            if go_home:
                self.tap("back")
                self.wait_seen(["home"], 10)
        except NeedsAttention as e:
            r.status, r.reason = "needs_attention", str(e)
        return r


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--profile", default="knowledge/profiles/mumu-cn.json")
    p.add_argument("--stay", action="store_true", help="Stay on the mission screen at the end")
    p.add_argument("--save-dir", default=None)
    args = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from ak_backend import open_backend

    save_dir = Path(args.save_dir) if args.save_dir else Path("tmp") / "daily_missions" / time.strftime("%Y%m%d_%H%M%S")
    try:
        with open_backend(load_cfg(args.profile)) as be:
            runner = DailyMissions(be, ScreenDetector(), save_dir=save_dir)
            res = runner.run(go_home=not args.stay)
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
