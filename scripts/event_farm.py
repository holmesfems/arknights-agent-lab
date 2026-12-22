"""Event farm-stage choice for the MuMu CN client (1600x900).

Each event is set up once by hand in templates/mumu-cn-1600x900/events/<code>/event.json
(route from the home banner to the stage map, the farm stages, the battle end time) with
the label / title templates of its stages. Until the end time, the daily farm:
home banner -> event hub -> stage map -> for each farm stage, open the drop's item card and
read 库存 -> pick the stage whose drop is the lowest -> leave the stage screen open for
daily_farm (代理指挥 ×N until sanity runs out).

The banner is verified against the event's hub template; if another event / two banners
show, the run stops for the human (user policy: unregistered events need a decision).

Usage:
  python scripts/event_farm.py            # print the stocks and the chosen stage
  python scripts/event_farm.py --event ds
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

import cv2
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from cv_files import read_image
from daily_base import ScreenRunner, find_all  # noqa: E402
from daily_farm import REF_H, REF_W, TEMPLATE_DIR, NeedsAttention, ScreenDetector, WinOcr, load_cfg, ocr_crop, vote  # noqa: E402

EVENTS_DIR = TEMPLATE_DIR / "events"
END_MARGIN = timedelta(hours=1)
MAP_REGION = (0, 90, 1100, 720)
TITLE_REGION = (1110, 60, 1300, 185)
TAP = {
    "drop_icon": (1395, 640),  # the stage's second reward icon (the material)
    "drop_item": (532, 338),  # 概率掉落 item in the drop list
    "back": (55, 48),
}
STOCK_VARIANTS = (((1186, 292, 1258, 338), 3, False), ((1186, 292, 1258, 338), 3, True), ((1180, 288, 1262, 340), 2, False))


def parse_stock(text: str) -> int | None:
    digits = re.sub(r"[^\d]", "", text or "")
    return int(digits) if digits and len(digits) <= 5 else None


def load_event(code: str, events_dir: Path = EVENTS_DIR) -> dict[str, Any]:
    d = events_dir / code
    cfg = json.loads((d / "event.json").read_text(encoding="utf-8"))
    cfg["dir"] = d
    return cfg


def active_events(now: datetime, events_dir: Path = EVENTS_DIR) -> list[dict[str, Any]]:
    out = []
    for p in sorted(events_dir.glob("*/event.json")):
        cfg = load_event(p.parent.name, events_dir)
        if now < datetime.fromisoformat(cfg["battle_end"]) - END_MARGIN:
            out.append(cfg)
    return out


@dataclass
class EventResult:
    status: str = "ok"
    reason: str = ""
    event: str = ""
    stocks: dict[str, int | None] = field(default_factory=dict)
    chosen: str | None = None
    notes: list[str] = field(default_factory=list)
    screenshots: list[str] = field(default_factory=list)


class EventStage(ScreenRunner):
    TAP = TAP

    def __init__(self, be: Any, ocr: Any, detector: ScreenDetector, event: dict[str, Any], save_dir: Path | None = None,
                 **kw: Any) -> None:
        super().__init__(be, ocr, detector, save_dir, **kw)
        self.ev = event
        d: Path = event["dir"]
        self.hub = read_image(d / event["hub"]["template"])
        self.labels = {st: read_image(d / f"label_{st}.png") for st in event["stages"]}
        self.titles = {st: read_image(d / f"title_{st}.png") for st in event["stages"]}
        self.result = EventResult(event=event["name"])

    # -- reading
    def hub_seen(self, bgr: np.ndarray) -> bool:
        x0, y0, x1, y1 = self.ev["hub"]["box"]
        return bool(find_all(bgr, self.hub, (x0 - 40, y0 - 40, x1 + 40, y1 + 40), 0.85))

    def label_at(self, bgr: np.ndarray, st: str) -> tuple[int, int] | None:
        hits = find_all(bgr, self.labels[st], MAP_REGION, 0.9)
        return (hits[0][1], hits[0][2]) if hits else None

    def map_seen(self, bgr: np.ndarray) -> bool:
        return any(self.label_at(bgr, st) for st in self.labels)

    def selected(self, bgr: np.ndarray) -> str | None:
        x0, y0, x1, y1 = TITLE_REGION
        reg = bgr[y0:y1, x0:x1]
        scores = sorted(((float(cv2.minMaxLoc(cv2.matchTemplate(reg, t, cv2.TM_CCOEFF_NORMED))[1]), st)
                         for st, t in self.titles.items()), reverse=True)
        if scores and scores[0][0] >= 0.95 and (len(scores) == 1 or scores[0][0] - scores[1][0] >= 0.05):
            return scores[0][1]
        return None

    def wait_for(self, check: Callable[[np.ndarray], bool], what: str, timeout_s: float) -> np.ndarray:
        t0 = self.clock()
        while True:
            bgr = self.frame()
            if check(bgr):
                return bgr
            if self.clock() - t0 > timeout_s:
                self.snapshot(bgr, f"timeout_{what}")
                raise NeedsAttention(f"waited {timeout_s:.0f}s for the event {what}")
            self.sleep(self.poll_s)

    # -- steps
    def enter(self) -> None:
        self.wait_seen(["home"], 10)
        self.sleep(1.0)
        source: Callable[[np.ndarray], bool] = lambda b: self.seen(b, "home")
        for step in self.ev["route"]:
            self.route_tap(step, source)
            check = self.hub_seen if step["expect"] == "hub" else self.map_seen
            source = check
            if "drag" in step:
                self.scroll_until(check, step)
            self.wait_for(check, step["expect"], step["timeout"])
            self.sleep(1.5)

    def route_tap(self, step: dict[str, Any], source: Callable[[np.ndarray], bool], tries: int = 3,
                  leave_s: float = 8.0) -> None:
        """Tap a route step; if the source screen is still showing after leave_s, the tap was
        swallowed (2026-12-18: the home banner right after the annihilation step) -> tap again."""
        for i in range(tries):
            self.tap(f"route_{step['expect']}", tuple(step["tap"]))
            t0 = self.clock()
            while self.clock() - t0 < leave_s:
                self.sleep(self.poll_s)
                if not source(self.frame()):
                    return
            self.log.append(f"retry route_{step['expect']} ({i + 1})")
        bgr = self.frame()
        self.snapshot(bgr, f"stuck_before_{step['expect']}")
        raise NeedsAttention(f"route tap to the event {step['expect']} did nothing ({tries} tries)")

    def scroll_until(self, check: Callable[[np.ndarray], bool], step: dict[str, Any]) -> None:
        """Scrolling maps: after the screen settles, drag (e.g. to the map's right end) until check holds."""
        self.sleep(step.get("settle", 3.0))
        x0, y0, x1, y1 = step["drag"]
        for _ in range(step.get("drag_max", 3)):
            if check(self.frame()):
                return
            self.log.append(f"drag route_{step['expect']} ({x0},{y0})->({x1},{y1})")
            self.be.drag_rel(x0 / REF_W, y0 / REF_H, x1 / REF_W, y1 / REF_H, duration_ms=500, force=True)
            self.sleep(1.5)

    def select(self, st: str) -> None:
        bgr = self.frame()
        if self.selected(bgr) == st and self.det.classify(bgr) == "stage":
            return
        xy = self.label_at(bgr, st)
        if xy is None:
            self.snapshot(bgr, f"no_label_{st}")
            raise NeedsAttention(f"stage {st} not found on the event map")
        self.tap(f"stage_{st}", xy)
        self.sleep(2.0)
        bgr = self.frame()
        if self.selected(bgr) != st or self.det.classify(bgr) != "stage":
            self.snapshot(bgr, f"not_selected_{st}")
            raise NeedsAttention(f"stage {st} did not open")

    def read_stock(self, st: str) -> int | None:
        self.select(st)
        self.tap_expect("drop_icon", ["drop_list"], "stage", timeout_s=6)
        self.sleep(0.5)
        _, bgr = self.tap_expect("drop_item", ["item_stock"], "drop_list", timeout_s=6)
        self.sleep(0.5)
        bgr = self.frame()
        stock = vote([parse_stock(t) for t in self.ocr.read([ocr_crop(bgr, *v) for v in STOCK_VARIANTS])], 2)
        # The 常规掉落 header stays visible under the item card: wait for the card's 库存 to go,
        # or the next back lands while the card is still closing and is swallowed (2026-12-18).
        self.tap("back")
        self.wait_for(lambda b: self.seen(b, "drop_list") and not self.seen(b, "item_stock"), "drop_list", 6)
        self.sleep(0.5)
        self.tap_expect("back", ["stage"], "drop_list", timeout_s=6)
        self.sleep(0.8)
        return stock

    def choose(self) -> str:
        r = self.result
        for st in self.ev["stages"]:
            r.stocks[st] = self.read_stock(st)
        known = {st: n for st, n in r.stocks.items() if n is not None}
        if not known:
            raise NeedsAttention("no drop stock could be read")
        if len(known) < len(r.stocks):
            r.notes.append(f"unreadable stock: {[st for st in r.stocks if st not in known]}")
        r.chosen = min(known, key=lambda st: (known[st], list(self.ev["stages"]).index(st)))
        return r.chosen

    def goto(self) -> None:
        """Home -> the chosen farm stage's screen (raises NeedsAttention on anything unexpected)."""
        self.enter()
        self.select(self.choose())

    def run(self) -> EventResult:
        try:
            self.goto()
        except NeedsAttention as e:
            self.result.status, self.result.reason = "needs_attention", str(e)
        return self.result


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--profile", default="knowledge/profiles/mumu-cn.json")
    p.add_argument("--event", default=None, help="event folder name (default: the one active event)")
    p.add_argument("--save-dir", default=None)
    args = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from ak_backend import open_backend

    if args.event:
        ev = load_event(args.event)
    else:
        evs = active_events(datetime.now(timezone.utc))
        if len(evs) != 1:
            print(json.dumps({"status": "needs_attention", "reason": f"{len(evs)} active registered events"}, ensure_ascii=False))
            sys.exit(2)
        ev = evs[0]
    save_dir = Path(args.save_dir) if args.save_dir else Path("tmp") / "event_farm" / time.strftime("%Y%m%d_%H%M%S")
    try:
        with open_backend(load_cfg(args.profile)) as be:
            runner = EventStage(be, WinOcr(), ScreenDetector(), ev, save_dir=save_dir)
            res = runner.run()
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
