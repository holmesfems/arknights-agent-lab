"""Replay a battle timeline written by the agent (issue #4: plan once, execute without the LLM).

The agent writes the plan (when / who / where / direction / skill) as JSON; this script plays
it with the cost-bar clock (step_ctrl.wait-until) and stops as soon as the battle departs from
the plan, returning the state as numbers so the agent only has to think at that point.

Two file formats are accepted. New plans should be charts ("format": "chart/1", see chart.py): tactics
only, playable on the device and in a simulator. The pixel-based format below keeps working.

Timeline file (JSON):
  {
    "stage": "CF-8",
    "ref_size": [1600, 900],              # pixel coordinates below are in this frame size
    "start": ["cost>=0"],                 # optional checks before the first event
    "events": [
      {"tick": 0,   "op": "deploy", "name": "Lemuen", "card": 3, "tile": [820, 430], "dir": "right"},
      {"at": "cost>=20", "op": "skill", "name": "Lemuen", "unit": [820, 400], "skill": [1010, 520]},
      {"tick": 900, "op": "retreat", "unit": [820, 400], "retreat": [700, 330], "expect": ["killed>=10"]},
      {"tick": 950, "op": "click", "at_px": [800, 450]},
      {"tick": 960, "op": "speed"}
    ]
  }

Events run in order. The trigger is "tick" (ticks since the replay started, on the cost-bar clock)
or "at" (any wait-until condition, e.g. "cost>=20", "killed>=12"). "expect" lists conditions that
must hold once the trigger fired (numbers from state_detect: cost, killed, life, deploy_left,
ready_cards, scene==...). "card" is the index among the deploy cards found left to right, or
{"x": px}; the card must read ready. Deploying works while paused: the card is dragged to "tile"
(read the tile in the tilted view shown while a card is selected) and then swiped toward "dir".

Usage:
  python scripts/timeline.py --profile knowledge/profiles/mumu-cn.json play knowledge/stages/cf-8.timeline.json
  python scripts/timeline.py --profile knowledge/profiles/mumu-cn.json play plan.json --dry-run
  python scripts/timeline.py check plan.json
  python scripts/timeline.py plan chart.json                     # offline, choose board by stage
  python scripts/timeline.py --profile P.json play chart.json --roster roster.json
  python scripts/timeline.py --profile P.json play chart.json --board board.json --roster roster.json
Exit code: 0 = all events played, 2 = stopped on a deviation (see "deviation" / "reason"), 1 = error.
"""

from __future__ import annotations

import argparse
import json
import sys
from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
from typing import Any, Callable

import cv2

from ak_backend import GameBackend, open_backend
from ak_window import precise_sleep_ms
from chart import Chart, is_chart, load_chart, validate as validate_chart
from chart_board import Board, plan_tiles, resolve_board
from chart_ops import OpFailed
from state_detect import detect_state
from step_ctrl import (
    ObsOptions,
    TickCounter,
    parse_condition,
    read_bar,
    resolve_config,
    run_wait_until,
)

OPS = {"deploy", "skill", "retreat", "click", "speed", "pause_click"}
DIRS = {"right": (1, 0), "left": (-1, 0), "up": (0, -1), "down": (0, 1)}
SWIPE_PX = 160  # direction swipe length in the reference frame


def validate(tl: dict[str, Any]) -> list[str]:
    errs: list[str] = []
    evs = tl.get("events")
    if not isinstance(evs, list) or not evs:
        return ["'events' must be a non-empty list"]
    last_tick = -1.0
    for i, ev in enumerate(evs):
        where = f"event #{i}"
        op = ev.get("op")
        if op not in OPS:
            errs.append(f"{where}: op must be one of {sorted(OPS)}")
        if ("tick" in ev) == ("at" in ev):
            errs.append(f"{where}: give exactly one of 'tick' or 'at'")
        if "tick" in ev:
            if float(ev["tick"]) < last_tick:
                errs.append(f"{where}: ticks must not go backwards ({ev['tick']} < {last_tick})")
            last_tick = float(ev["tick"])
        for c in ([ev["at"]] if "at" in ev else []) + list(ev.get("expect", [])):
            try:
                parse_condition(c)
            except ValueError as e:
                errs.append(f"{where}: {e}")
        need = {"deploy": ["card", "tile", "dir"], "skill": ["unit", "skill"], "retreat": ["unit", "retreat"], "click": ["at_px"]}
        for k in need.get(op, []):
            if k not in ev:
                errs.append(f"{where}: {op} needs '{k}'")
        if op == "deploy" and ev.get("dir") not in DIRS:
            errs.append(f"{where}: dir must be one of {sorted(DIRS)}")
    for c in tl.get("start", []):
        try:
            parse_condition(c)
        except ValueError as e:
            errs.append(f"start: {e}")
    return errs


def condition_values(state: dict[str, Any]) -> dict[str, Any]:
    v: dict[str, Any] = {k: state.get(k) for k in ("scene", "cost", "life", "deploy_left")}
    if state.get("enemies"):
        v["killed"] = state["enemies"][0]
    cards = state.get("cards")
    if cards is not None:
        known = [c["ready"] for c in cards if c.get("ready") is not None]
        v["ready_cards"] = sum(known) if known else None
    return v


def failed_checks(conds: list[str], state: dict[str, Any]) -> list[str]:
    vals = condition_values(state)
    return [c for c in conds if not parse_condition(c).check(vals)]


class Player:
    def __init__(self, be: GameBackend, cfg: dict[str, Any], tl: dict[str, Any], dry_run: bool = False,
                 event_timeout_ms: float = 60000.0, settle_ms: float = 90.0,
                 reader: Callable[[Any], dict[str, Any]] | None = None) -> None:
        """`reader(frame) -> state with "bar_width"` replaces the screen reading (tests)."""
        self.be, self.cfg, self.tl, self.dry_run = be, cfg, tl, dry_run
        self.reader = reader
        self.ref_w, self.ref_h = tl.get("ref_size", [1600, 900])
        self.event_timeout_ms = event_timeout_ms
        self.settle_ms = settle_ms
        self.ticks = 0.0
        self.log: list[dict[str, Any]] = []

    # -- helpers
    def rel(self, px: list[float]) -> tuple[float, float]:
        return px[0] / self.ref_w, px[1] / self.ref_h

    def state(self) -> dict[str, Any]:
        arr = self.be.capture_full()
        if self.reader is not None:
            st = dict(self.reader(arr))
            st["_bar_width"] = st.pop("bar_width", None)
            return st
        bar = read_bar(arr, self.cfg)
        st = detect_state(arr, self.cfg.get("profile"), cost_bar=bar)
        st["_bar_width"] = bar["width"] if bar else None
        return st

    def click(self, px: list[float]) -> None:
        rx, ry = self.rel(px)
        self.be.click_rel(rx, ry, hold_ms=self.cfg["hold_ms"])

    def drag(self, a: list[float], b: list[float], duration_ms: float = 350.0) -> None:
        (x0, y0), (x1, y1) = self.rel(a), self.rel(b)
        self.be.drag_rel(x0, y0, x1, y1, duration_ms=duration_ms)

    def pause_click(self, px: list[float]) -> None:
        """Resume -> click (a deployed unit cannot be selected while paused) -> pause."""
        prx, pry = self.cfg["buttons"]["pause_btn"]
        self.be.click_rel(prx, pry, hold_ms=self.cfg["hold_ms"])
        precise_sleep_ms(25.0)
        self.click(px)
        precise_sleep_ms(25.0)
        self.be.click_rel(prx, pry, hold_ms=self.cfg["hold_ms"])

    # -- ops (all start and end paused)
    def do_op(self, ev: dict[str, Any], st: dict[str, Any]) -> str | None:
        op = ev["op"]
        if op == "deploy":
            cards = st.get("cards") or []
            spec = ev["card"]
            if isinstance(spec, dict):
                card = min(cards, key=lambda c: abs(c["x"] - spec["x"]), default=None)
                if card is not None and abs(card["x"] - spec["x"]) > 60:
                    card = None
            else:
                card = cards[int(spec)] if 0 <= int(spec) < len(cards) else None
            if card is None:
                return f"card {spec} not found ({len(cards)} cards)"
            if card.get("ready") is False and not self.dry_run:
                return f"card {spec} is not ready (cost {st.get('cost')})"
            card_px = [card["x"], 800.0 * self.ref_h / 900.0]
            tile = ev["tile"]
            dx, dy = DIRS[ev["dir"]]
            if not self.dry_run:
                self.drag(card_px, tile)
                precise_sleep_ms(200.0)
                self.drag(tile, [tile[0] + dx * SWIPE_PX, tile[1] + dy * SWIPE_PX], duration_ms=250.0)
            return None
        if op == "skill":
            if not self.dry_run:
                self.pause_click(ev["unit"])
                precise_sleep_ms(120.0)
                self.click(ev["skill"])  # reserved while paused; fires when the game resumes
            return None
        if op == "retreat":
            if not self.dry_run:
                self.pause_click(ev["unit"])
                precise_sleep_ms(120.0)
                self.click(ev["retreat"])
            return None
        if op == "click":
            if not self.dry_run:
                self.click(ev["at_px"])
            return None
        if op == "pause_click":
            if not self.dry_run:
                self.pause_click(ev["at_px"])
            return None
        if op == "speed":
            if not self.dry_run:
                rx, ry = self.cfg["buttons"]["speed_btn"]
                self.be.click_rel(rx, ry, hold_ms=self.cfg["hold_ms"])
            return None
        return f"unknown op {op}"

    def play(self) -> dict[str, Any]:
        st = self.state()
        if st.get("scene") != "battle_paused":
            return self.result("deviation", f"start: game must be paused in battle (scene={st.get('scene')})", st)
        bad = failed_checks(self.tl.get("start", []), st)
        if bad:
            return self.result("deviation", f"start: {bad} do not hold", st)

        for i, ev in enumerate(self.tl["events"]):
            # 1. trigger
            if "tick" in ev:
                remaining = float(ev["tick"]) - self.ticks
                cond = f"ticks>={remaining:.1f}" if remaining > 0.5 else None
            else:
                cond = ev["at"]
            if cond is not None and not self.dry_run:
                w = run_wait_until(
                    self.be, self.cfg, [parse_condition(cond)], timeout_ms=float(ev.get("timeout_ms", self.event_timeout_ms)),
                    opts=ObsOptions(with_state=self.reader is None), settle_ms=self.settle_ms, reader=self.reader,
                )
                self.ticks += float(w.get("ticks_elapsed") or 0.0)
                st = self.state()
                if w.get("stopped_by") != cond:
                    return self.result("deviation", f"event #{i}: waiting for {cond} ended by {w.get('stopped_by')}", st, w)
            # 2. expectations (a dry run stays at the start, so they cannot be judged)
            bad = [] if self.dry_run else failed_checks(list(ev.get("expect", [])), st)
            if bad:
                return self.result("deviation", f"event #{i}: expected {bad}", st)
            # 3. action (paused); keep the cost-bar clock running across it
            tc = TickCounter(self.cfg["px_per_tick"], self.cfg["bar_px_at_phase0"])
            tc.update(st.get("_bar_width"))
            err = self.do_op(ev, st)
            if err:
                return self.result("deviation", f"event #{i}: {err}", st)
            precise_sleep_ms(0.0 if self.dry_run else self.settle_ms)
            st = self.state()
            self.ticks += tc.update(st.get("_bar_width"))
            self.log.append({"event": i, "op": ev["op"], "name": ev.get("name"), "tick": round(self.ticks, 1),
                             "cost": st.get("cost"), "killed": (st.get("enemies") or [None])[0]})
        return self.result("done", None, st)

    def result(self, status: str, reason: str | None, st: dict[str, Any], wait: dict[str, Any] | None = None) -> dict[str, Any]:
        st = {k: v for k, v in st.items() if not k.startswith("_")}
        out: dict[str, Any] = {"status": status, "stage": self.tl.get("stage"), "ticks": round(self.ticks, 1),
                               "played": self.log, "state": st}
        if reason:
            out["deviation" if status == "deviation" else "error"] = reason
        if wait is not None:
            out["wait"] = {k: wait.get(k) for k in ("stopped_by", "ticks_elapsed", "at_stop")}
        if self.dry_run:
            out["dry_run"] = True
        return out


def play_chart(chart: Chart, board: Board, args: argparse.Namespace) -> dict[str, Any]:
    from battle_recording import BattleRecording
    from battle_clock import load_marks
    from chart_device import DeviceOps, missing_marks, rehearse, scene_problems, screen_reader
    from chart_ops import methods_from_profile, run_chart
    from scene_match import load_scenes
    from squad_roster import Roster

    cfg = resolve_config(argparse.Namespace(profile=args.profile))
    reader = screen_reader(cfg, Roster.load(args.roster))
    methods = methods_from_profile(cfg["profile"])
    marks = load_marks(args.marks) if args.marks else None
    unknown = missing_marks(chart, marks)
    if unknown and not args.dry_run:
        raise SystemExit(f"the chart waits for enemies that --marks does not name: {', '.join(unknown)}")
    scenes = load_scenes(args.scenes) if args.scenes else None
    problems = [] if args.dry_run or args.record_scene else scene_problems(chart, scenes)
    if problems:
        raise SystemExit("; ".join(problems))
    with open_backend(cfg) as be, ExitStack() as resources:
        try:
            board.check_aspect(*be.get_size())
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        recording = None
        if args.record_video:
            recording = resources.enter_context(BattleRecording(args.record_video, be.capture_full))
            recording.mark(board.stage, kind="start")
        ops = DeviceOps(be, cfg, board, reader, start_time=args.time, marks=marks, scenes=scenes,
                        record_to=args.record_scene, recording=recording)
        if args.dry_run:
            result = rehearse(chart, ops)
        else:
            result = run_chart(chart, ops, methods, cruise=args.cruise, timeout_s=args.event_timeout_ms / 1000.0,
                               record=args.record_steps if args.record_scene else 0)
        if recording:
            stopped = result["status"] == "stopped"
            recording.mark(str(result.get("reason") or result["status"]), kind="error" if stopped else "seen")
            result["recording"] = str(args.record_video)
        return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", help="Profile JSON")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_chk = sub.add_parser("check", help="Validate a timeline file (no game needed)")
    p_chk.add_argument("timeline")
    p_plan = sub.add_parser("plan", help="Resolve chart tiles for both views offline (no game or roster needed)")
    p_play = sub.add_parser("play", help="Replay a timeline; stops on the first deviation")
    for parser in (p_plan, p_play):
        parser.add_argument("timeline")
        parser.add_argument("--stage", help="Chart only: stage name if absent in the chart")
        parser.add_argument("--board", type=Path, help="Chart only: explicit calibration instead of lookup by stage")
    p_play.add_argument("--dry-run", action="store_true", help="Read the screen and check cards/expectations, never click")
    p_play.add_argument("--record-video", metavar="DIR", type=Path,
                        help="Chart only: record frames and operation markers into a new folder (30 fps, up to 10 min)")
    p_play.add_argument("--event-timeout-ms", type=float, default=60000.0)
    p_play.add_argument("--roster", help="Chart only: roster.json from squad_roster.py read")
    p_play.add_argument("--marks", help="Chart only: known enemy appearances that set the clock right (battle_clock.py learn)")
    p_play.add_argument("--scenes", help="Chart only: templates for after_match (scene_match.py build)")
    p_play.add_argument("--record-scene", metavar="DIR",
                        help="Chart only: play up to the first after_match step whose scene is not in --scenes, record its moment in small steps and stop")
    p_play.add_argument("--record-steps", type=int, default=130, help="Small steps to record, 5 per game frame (default 130)")
    p_play.add_argument("--time", type=float, default=0.0,
                        help="Chart only: battle seconds already passed, to within half a second (default 0)")
    p_play.add_argument("--cruise", choices=["normal", "fast"], default="normal",
                        help="Chart only: speed of waits without a precision")
    args = ap.parse_args(argv)

    tl = json.loads(Path(args.timeline).read_text(encoding="utf-8-sig"))
    new = is_chart(tl)
    errs = validate_chart(tl) if new else validate(tl)
    if args.cmd == "check" or errs:
        print(json.dumps({"ok": not errs, "errors": errs, "format": "chart/1" if new else "timeline",
                          "events": len(tl.get("steps" if new else "events") or [])}, ensure_ascii=False, indent=2))
        return 1 if errs else 0

    if new:
        chart = load_chart(tl)
        try:
            board = resolve_board(chart, args.board, args.stage)
            plan = plan_tiles(chart, board)
        except (OSError, ValueError, TypeError, KeyError, OpFailed, cv2.error) as exc:
            ap.error(str(exc))
        if args.cmd == "plan":
            print(json.dumps(plan, ensure_ascii=False))
            return 0
        if not args.roster:
            ap.error("playing a chart needs --roster")
        res = play_chart(replace(chart, stage=board.stage), board, args)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return {"done": 0, "stopped": 2, "dry_run": 2 if res.get("problems") else 0}[res["status"]]

    if args.cmd == "plan" or args.stage is not None or args.board is not None or args.record_video:
        ap.error("plan, --stage, --board and --record-video require a chart/1 file")
    cfg = resolve_config(argparse.Namespace(profile=args.profile))
    with open_backend(cfg) as be:
        res = Player(be, cfg, tl, dry_run=args.dry_run, event_timeout_ms=args.event_timeout_ms).play()
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return {"done": 0, "deviation": 2}.get(res["status"], 1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # names are Japanese / Chinese; the Windows console default is cp932
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
