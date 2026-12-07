"""All dailies in one go for the MuMu CN client (1600x900), in the user's order:

1. annihilation (当期委托 with 全权委托, until 1800 / cards / sanity run out)
2. sanity farm: the registered event's lowest-stock farm stage (event_farm.py) while an
   event is active; no registered event -> skipped and reported (resource stages: TODO)
3. base maintenance (daily_base.py)
4. public recruitment (daily_recruit.py)
5. credit shop (daily_shop.py)
6. mission rewards (daily_missions.py)

Each step starts and ends on the home screen. A step that ends anywhere else stops the
chain (nothing is tapped on an unknown screen); a step that only needs the human (e.g.
no proxy cards) is reported and the chain goes on.

Usage:
  python scripts/daily_all.py
  python scripts/daily_all.py --skip annihilation,farm
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from annihilation import Annihilation  # noqa: E402
from daily_base import DailyBase  # noqa: E402
from daily_farm import DailyFarm, ScreenDetector, WinOcr, load_cfg, to_ref_bgr  # noqa: E402
from daily_missions import DailyMissions  # noqa: E402
from daily_recruit import DailyRecruit  # noqa: E402
from daily_shop import DailyShop  # noqa: E402
from event_farm import EventStage, active_events  # noqa: E402

STEPS = ("annihilation", "farm", "base", "recruit", "shop", "missions")


def summary(res: Any) -> dict[str, Any]:
    d = {k: v for k, v in res.__dict__.items() if k not in ("screenshots",)}
    if "slots" in d:
        d["slots"] = [s.__dict__ for s in d["slots"]]
    return d


class DailyAll:
    def __init__(self, be: Any, det: ScreenDetector, save_root: Path | None, now: Callable[[], datetime],
                 factories: dict[str, Callable[..., Any]] | None = None, **kw: Any) -> None:
        self.be, self.det, self.save_root, self.now, self.kw = be, det, save_root, now, kw
        self.f = factories or {}
        self.report: dict[str, Any] = {}

    def make(self, name: str, default: Callable[..., Any], *args: Any) -> Any:
        save = self.save_root / name if self.save_root else None
        return self.f.get(name, default)(self.be, *args, save_dir=save, **self.kw)

    def on_home(self) -> bool:
        return self.det.score(to_ref_bgr(self.be.capture_full()), "home") >= 0.85

    def step_annihilation(self) -> dict[str, Any]:
        return summary(self.make("annihilation", Annihilation, WinOcr(), self.det).run())

    def step_farm(self) -> dict[str, Any]:
        evs = active_events(self.now())
        if len(evs) != 1:
            return {"status": "needs_human",
                    "reason": "no registered active event (resource stages not scripted yet)" if not evs
                    else f"{len(evs)} registered events active"}
        ev_runner = self.make("event", lambda be, *a, **k: EventStage(be, *a, **k), WinOcr(), self.det, evs[0])
        farm = self.make("farm", DailyFarm, WinOcr(), self.det)
        res = farm.run(entry=ev_runner.goto)
        out = summary(res)
        out["event"] = summary(ev_runner.result)
        return out

    def step_base(self) -> dict[str, Any]:
        return summary(self.make("base", DailyBase, WinOcr(), self.det).run())

    def step_recruit(self) -> dict[str, Any]:
        return summary(self.make("recruit", DailyRecruit, WinOcr(lang="zh-Hans-CN"), self.det).run())

    def step_shop(self) -> dict[str, Any]:
        return summary(self.make("shop", DailyShop, None, self.det).run())

    def step_missions(self) -> dict[str, Any]:
        return summary(self.make("missions", DailyMissions, self.det).run())

    def run(self, skip: set[str] = frozenset()) -> dict[str, Any]:
        status = "ok"
        for name in STEPS:
            if name in skip:
                self.report[name] = {"status": "skipped_by_option"}
                continue
            res = getattr(self, f"step_{name}")()
            self.report[name] = res
            if res.get("status") not in ("ok", "skipped"):
                status = "needs_attention"
            if not self.on_home():
                self.report["stopped_after"] = name
                return {"status": "stopped", "steps": self.report}
        return {"status": status, "steps": self.report}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--profile", default="knowledge/profiles/mumu-cn.json")
    p.add_argument("--skip", default="", help=f"comma-separated steps to skip: {','.join(STEPS)}")
    p.add_argument("--save-dir", default=None)
    args = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from ak_backend import open_backend

    skip = {s.strip() for s in args.skip.split(",") if s.strip()}
    bad = skip - set(STEPS)
    if bad:
        raise SystemExit(f"unknown step(s): {sorted(bad)}")
    save_root = Path(args.save_dir) if args.save_dir else Path("tmp") / "daily_all" / time.strftime("%Y%m%d_%H%M%S")
    try:
        with open_backend(load_cfg(args.profile)) as be:
            out = DailyAll(be, ScreenDetector(), save_root, now=lambda: datetime.now(timezone.utc)).run(skip)
        print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
        code = 0 if out["status"] == "ok" else 2
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"status": "error", "reason": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        code = 1
    sys.exit(code)


if __name__ == "__main__":
    main()
