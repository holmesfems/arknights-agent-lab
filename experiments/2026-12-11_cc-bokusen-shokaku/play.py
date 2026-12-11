"""Deterministic game-time replay runner for CC Bokusen-shokaku (MuMu 1600x900).

Usage:
  python experiments/2026-12-11_cc-bokusen-shokaku/play.py run.yaml [--start|--retry] [--from ID] [--to ID]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(r"G:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab")
sys.path.insert(0, str(ROOT / "scripts"))

import cv2
from ak_backend import open_backend
import state_detect

PAUSE_XY = (1512, 58)
SKILL_XY = (1036, 486)
RETREAT_XY = (755, 285)
CLOSE_PANEL_XY = (1550, 250)
SPEED_MULT = {"paused": 0.0, "slow": 0.2, "1x": 1.0, "2x": 2.0}


def load_plan(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    try:
        import yaml  # type: ignore
        return yaml.safe_load(text)
    except ImportError:
        return json.loads(text)


class Runner:
    def __init__(self, profile_path: Path, out_dir: Path):
        self.cfg = json.loads(profile_path.read_text(encoding="utf-8"))
        self.be = open_backend(self.cfg)
        self.W, self.H = self.be.get_size()
        self.out_dir = out_dir
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.game_t = 0.0
        self.log_rows: list[dict[str, Any]] = []
        self.alerts: list[dict[str, Any]] = []

    def close(self) -> None:
        self.be.close()

    def rel(self, x: float, y: float) -> tuple[float, float]:
        return x / self.W, y / self.H

    def tap(self, x: float, y: float, hold: int = 18) -> None:
        self.be.click_rel(*self.rel(x, y), hold_ms=hold, force=True)

    def drag(self, x0: float, y0: float, x1: float, y1: float, ms: int = 600) -> None:
        self.be.drag_rel(
            *self.rel(x0, y0), *self.rel(x1, y1),
            duration_ms=ms, force=True, start_hold_ms=150, end_hold_ms=300,
        )

    def frame(self):
        return self.be.capture_full()

    def state(self, f=None) -> dict[str, Any]:
        if f is None:
            f = self.frame()
        return state_detect.detect_state(f, self.cfg)

    def shot(self, name: str, f=None, scale: float = 0.5) -> dict[str, Any]:
        if f is None:
            f = self.frame()
        g = cv2.resize(f, None, fx=scale, fy=scale)
        cv2.imwrite(
            str(self.out_dir / f"{name}.jpg"),
            cv2.cvtColor(g, cv2.COLOR_RGB2BGR),
            [cv2.IMWRITE_JPEG_QUALITY, 85],
        )
        s = self.state(f)
        s_clean = {k: v for k, v in s.items() if k != "cards"}
        s_clean["game_t"] = round(self.game_t, 2)
        return s_clean

    def ensure_paused(self, timeout_s: float = 60.0) -> dict[str, Any]:
        t0 = time.time()
        while time.time() - t0 < timeout_s:
            s = self.state()
            if s.get("scene") == "battle_paused":
                return s
            if s.get("scene") == "battle_running":
                for _ in range(40):
                    self.tap(*PAUSE_XY)
                    time.sleep(0.32)
                    s2 = self.state()
                    if s2.get("scene") == "battle_paused":
                        return s2
                break
            time.sleep(0.05)
        return self.state()

    def start_battle(self, mode: str) -> dict[str, Any]:
        if mode == "start":
            self.tap(1380, 650)
        elif mode == "retry":
            self.tap(*CLOSE_PANEL_XY)
            time.sleep(0.25)
            self.tap(95, 65)
            time.sleep(0.6)
            self.tap(800, 420)
        self.game_t = 0.0
        return self.ensure_paused()

    def run_ms(self, ms: int, speed_mult: float = 1.0) -> dict[str, Any]:
        self.tap(*PAUSE_XY)
        time.sleep(ms / 1000.0)
        self.tap(*PAUSE_XY)
        time.sleep(0.3)
        self.game_t += (ms / 1000.0) * speed_mult
        return self.state()

    @staticmethod
    def matches(st, condition):
        en = st.get("enemies")
        values = {"cost": st.get("cost"), "deploy_left": st.get("deploy_left"),
                  "enemies": en[0] if isinstance(en, list) and len(en) == 2 else None}
        for key, target in condition.items():
            actual = values[key]
            if not isinstance(actual, int):
                return False
            if (actual != target if key == "deploy_left" else actual < target):
                return False
        return True

    @staticmethod
    def panel_visible(frame):
        # The speed icon is often unreadable even when selected. Check the
        # cyan HP line at the left of the operator panel independently.
        h, w = frame.shape[:2]
        strip = frame[round(.452*h):round(.469*h), :w//4].astype("int16")
        blue = (strip[:,:,2] > 140) & (strip[:,:,2]-strip[:,:,0] > 90)
        return blue.mean(axis=1).max() > .15

    def wait_condition(self, step, condition, selected=False):
        if not condition or not condition.keys() <= {"cost", "enemies", "deploy_left"}:
            raise ValueError(f"invalid condition {condition}")
        timeout = float(step.get("timeout", 35))
        minimum = int(step.get("min_ms", 0))/1000
        stable = int(step.get("stable_frames", 2 if selected else 1))
        if stable < 1 or not 0 <= minimum < timeout:
            raise ValueError("invalid wait limits")
        if selected:
            before = self.state()
            if before.get("scene") != "battle_paused":
                return before, "selection requires a paused battle"
            self.select_unit(int(step["x"]), int(step["y"]))
        frame = self.frame()
        st = self.state(frame)
        if st.get("scene") != "battle_paused" or st.get("life") == 0:
            return st, "wait requires a paused battle"
        if selected and not self.panel_visible(frame):
            return st, "unit panel not detected"
        start = time.monotonic()
        # An event may already have happened while the panel was opening.
        hits = 0
        running = False
        reason = "condition timeout"
        while time.monotonic()-start < timeout:
            elapsed = time.monotonic()-start
            if st.get("scene") not in ("battle_running", "battle_paused") or st.get("life") == 0:
                reason = "battle exited during wait"
                break
            if selected and not self.panel_visible(frame):
                reason = "lost selected unit"
                break
            if elapsed >= minimum and self.matches(st, condition):
                hits += 1
                if hits >= stable:
                    reason = None
                    break
            else:
                hits = 0
                if not running:
                    self.tap(*PAUSE_XY)
                    running = True
                    start = time.monotonic()
            time.sleep(.035 if selected else .08)
            frame = self.frame()
            st = state_detect.detect_state(frame, self.cfg, with_cards=False)
        elapsed = time.monotonic()-start if running else 0
        if running:
            if st.get("scene") == "battle_running":
                self.tap(*PAUSE_XY)
                time.sleep(.3)
            self.game_t += elapsed * (.2 if selected else 2 if st.get("speed") == "2x" else 1)
        frame = self.frame()
        st = self.state(frame)
        self.wait_log = {"waited": round(elapsed, 3), "condition": condition,
                         "observed": {k: st.get(k) for k in condition}}
        if st.get("scene") != "battle_paused" or st.get("life") == 0:
            reason = reason or "pause not confirmed"
        elif selected and not self.panel_visible(frame):
            reason = "lost selected unit after pause"
        elif not self.matches(st, condition):
            reason = reason or "condition changed during pause"
        return st, reason

    def select_unit(self, x: int, y: int) -> dict[str, Any]:
        self.tap(*PAUSE_XY)
        time.sleep(0.03)
        self.tap(x, y)
        time.sleep(0.08)
        self.tap(*PAUSE_XY)
        time.sleep(0.3)
        self.game_t += 0.11
        return self.state()

    def do_deploy(self, step: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        before = self.state()
        cx = int(step["card_x"])
        tx, ty = int(step["tx"]), int(step["ty"])
        drag_ms = int(step.get("drag_ms", 600))
        direction = step.get("dir", "none")
        sx, sy = int(step.get("swipe_x", tx)), int(step.get("swipe_y", ty))
        expect_drop = step.get("expect_deploy_drop", True)
        expect_cost_drop = bool(step.get("expect_cost_drop", False))
        select_first = bool(step.get("select_first", False))

        for attempt in range(2):
            if select_first:
                self.tap(cx, 820)
                time.sleep(0.25)
            self.drag(cx, 820, tx, ty, ms=drag_ms)
            time.sleep(0.35)
            if direction != "none":
                dx, dy = {
                    "left": (-230, 0),
                    "right": (230, 0),
                    "up": (0, -230),
                    "down": (0, 230),
                }[direction]
                self.drag(sx, sy, sx + dx, sy + dy, ms=250)
                time.sleep(0.35)
            after = self.state()
            ok = True
            if expect_drop:
                b_dl, a_dl = before.get("deploy_left"), after.get("deploy_left")
                if not (isinstance(b_dl, int) and isinstance(a_dl, int) and a_dl < b_dl):
                    ok = False
            if expect_cost_drop:
                b_c, a_c = before.get("cost"), after.get("cost")
                if not (isinstance(b_c, int) and isinstance(a_c, int) and a_c < b_c):
                    ok = False
            if ok:
                return after, True
            if attempt == 0:
                print(
                    f"  [retry deploy] {step.get('id')} deploy_left {before.get('deploy_left')}->{after.get('deploy_left')} "
                    f"cost {before.get('cost')}->{after.get('cost')}",
                    flush=True,
                )
                self.tap(*CLOSE_PANEL_XY)
                time.sleep(0.25)
        return self.state(), False

    def do_skill(self, step: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        x, y = int(step["x"]), int(step["y"])
        sx, sy = int(step.get("skill_x", SKILL_XY[0])), int(step.get("skill_y", SKILL_XY[1]))
        wait_budget_ms = int(step.get("wait_ready_ms", 2000))
        waited_ms = 0
        max_attempts = max(10, wait_budget_ms // 600 + 3)
        for attempt in range(max_attempts):
            st = self.select_unit(x, y)
            if st.get("speed") != "1x":
                self.tap(sx, sy)
                time.sleep(0.3)
                after = self.state()
                if after.get("speed") == "1x":
                    return after, True
                self.tap(*CLOSE_PANEL_XY)
                time.sleep(0.2)
                if waited_ms >= wait_budget_ms:
                    return self.state(), False
                print(f"  [wait skill] {step.get('id')} not ready yet, running 600ms", flush=True)
                self.run_ms(600)
                waited_ms += 600
            else:
                if attempt >= 1:
                    return st, False
                print(f"  [retry sel] {step.get('id')} unit not selected at ({x},{y})", flush=True)
        return self.state(), False

    def do_retreat(self, step: dict[str, Any]) -> dict[str, Any]:
        before = self.state()
        x, y = int(step["x"]), int(step["y"])
        rx, ry = int(step.get("retreat_x", RETREAT_XY[0])), int(step.get("retreat_y", RETREAT_XY[1]))
        for attempt in range(2):
            st = self.select_unit(x, y)
            if st.get("speed") != "1x":
                self.tap(rx, ry)
                time.sleep(0.35)
                after = self.state()
                b_dl, a_dl = before.get("deploy_left"), after.get("deploy_left")
                if isinstance(b_dl, int) and isinstance(a_dl, int) and a_dl > b_dl:
                    return after
            if attempt == 0:
                print(f"  [retry retreat] {step.get('id')}", flush=True)
                self.tap(*CLOSE_PANEL_XY)
                time.sleep(0.2)
        return self.state()

    def check_assertions(self, step: dict[str, Any], st: dict[str, Any]) -> tuple[list[str], str | None]:
        warns: list[str] = []
        if st.get("life") == 0 or st.get("scene") == "other":
            return warns, f"battle failed or exited (scene={st.get('scene')}, life={st.get('life')})"
        exp = step.get("expect") or {}
        if "deploy_left" in exp and st.get("deploy_left") != exp["deploy_left"]:
            return warns, f"deploy_left expected {exp['deploy_left']}, got {st.get('deploy_left')}"
        if "min_enemies" in exp:
            en = st.get("enemies")
            if not (isinstance(en, list) and len(en) == 2 and en[0] >= exp["min_enemies"]):
                warns.append(f"enemies expected >={exp['min_enemies']}, got {en}")
        if "max_enemies" in exp:
            en = st.get("enemies")
            if not (isinstance(en, list) and len(en) == 2 and en[0] <= exp["max_enemies"]):
                warns.append(f"enemies expected <={exp['max_enemies']}, got {en}")
        if "min_cost" in exp:
            c = st.get("cost")
            if not (isinstance(c, int) and c >= exp["min_cost"]):
                warns.append(f"cost expected >={exp['min_cost']}, got {c}")
        return warns, None

    def execute_step(self, step: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
        op = step["op"]
        skill_ok = True
        deploy_ok = True
        self.wait_log = {}
        wait_error = None
        if "when" in step:
            if op not in ("skill", "retreat"):
                raise ValueError("when requires skill or retreat")
            st, wait_error = self.wait_condition(step, step["when"], selected=True)
            if wait_error is None:
                prefix, coords = ("skill", SKILL_XY) if op == "skill" else ("retreat", RETREAT_XY)
                self.tap(int(step.get(prefix+"_x", coords[0])), int(step.get(prefix+"_y", coords[1])))
                time.sleep(.35)
                frame = self.frame()
                after = self.state(frame)
                if after.get("scene") != "battle_paused" or self.panel_visible(frame):
                    wait_error = f"{op} not confirmed"
                elif op == "retreat" and (not isinstance(after.get("deploy_left"), int)
                        or not isinstance(st.get("deploy_left"), int)
                        or after["deploy_left"] != st["deploy_left"] + 1):
                    wait_error = "retreat did not free a slot"
                st = after
        elif op == "run":
            ms = int(step["ms"])
            speed = float(step.get("speed_mult", 1.0))
            if "sync" in step:
                from gauge import read_fill
                sync = step["sync"]
                frame = self.frame()
                st = self.state(frame)
                at = read_fill(frame, sync["cycle"])
                low, high = sync["range"]
                if (st.get("scene") != "battle_paused" or st.get("speed") != "1x"
                        or not low <= at <= high or at >= sync["target"]):
                    wait_error = f"unconfirmed gauge anchor ({at:.2f} s)"
                else:
                    self.game_t = at
                    ms = round((sync["target"]-at)*1000/speed)
                    self.wait_log = {"gauge_s": round(at, 3), "adjusted_ms": ms}
            if not wait_error:
                st = self.run_ms(ms, speed)
        elif op == "until":
            condition = {k: step[k] for k in ("cost", "enemies", "deploy_left") if k in step}
            st, wait_error = self.wait_condition(step, condition)
        elif op in ("deploy", "device"):
            if op == "device" and "expect_deploy_drop" not in step:
                step = {**step, "expect_deploy_drop": False}
            st, deploy_ok = self.do_deploy(step)
        elif op == "skill":
            st, skill_ok = self.do_skill(step)
        elif op == "retreat":
            st = self.do_retreat(step)
        elif op == "tap":
            self.tap(int(step["x"]), int(step["y"]))
            time.sleep(0.3)
            st = self.state()
        elif op == "shot":
            st = self.shot(step.get("name", step["id"]))
        else:
            raise ValueError(f"Unknown op: {op}")

        if step.get("shot"):
            self.shot(str(step["shot"]))
        warns, err = self.check_assertions(step, st)
        err = wait_error or err
        if not deploy_ok and err is None:
            err = f"deploy/device did not take effect (cost={st.get('cost')}, deploy_left={st.get('deploy_left')})"
        if not skill_ok and err is None:
            err = f"skill failed to activate at ({step.get('x')},{step.get('y')})"
        clean = {k: v for k, v in st.items() if k != "cards"}
        clean.update(self.wait_log)
        clean["id"] = step["id"]
        clean["op"] = op
        clean["game_t"] = round(self.game_t, 2)
        if warns:
            shot_name = f"warn_{step['id']}"
            self.shot(shot_name)
            clean["warns"] = warns
            self.alerts.append({
                "level": "warn",
                "id": step["id"],
                "game_t": clean["game_t"],
                "reasons": warns,
                "state": {k: clean.get(k) for k in ("cost", "enemies", "life", "deploy_left", "scene")},
                "shot": str(self.out_dir / f"{shot_name}.jpg"),
            })
        if err:
            shot_name = f"fail_{step['id']}"
            self.shot(shot_name)
            clean["error"] = err
            self.alerts.append({
                "level": "fatal",
                "id": step["id"],
                "game_t": clean["game_t"],
                "reasons": [err],
                "state": {k: clean.get(k) for k in ("cost", "enemies", "life", "deploy_left", "scene")},
                "shot": str(self.out_dir / f"{shot_name}.jpg"),
            })
        self.log_rows.append(clean)
        return clean, err


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan", type=Path)
    ap.add_argument("--start", action="store_true", help="Click Operation Start and pause at t=0")
    ap.add_argument("--retry", action="store_true", help="In-battle retry and pause at t=0")
    ap.add_argument("--from", dest="from_id", default=None, help="Start from step id (inclusive)")
    ap.add_argument("--to", dest="to_id", default=None, help="Stop after step id (inclusive)")
    ap.add_argument("--out", type=Path, default=ROOT / "tmp/cc/play")
    args = ap.parse_args()

    plan = load_plan(args.plan)
    steps: list[dict[str, Any]] = plan["steps"]
    runner = Runner(ROOT / "knowledge/profiles/mumu-cn.json", args.out)
    try:
        if args.start:
            st = runner.start_battle("start")
            print("START:", json.dumps({k: v for k, v in st.items() if k != "cards"}, ensure_ascii=False), flush=True)
        elif args.retry:
            st = runner.start_battle("retry")
            print("RETRY:", json.dumps({k: v for k, v in st.items() if k != "cards"}, ensure_ascii=False), flush=True)

        active = args.from_id is None
        for step in steps:
            sid = str(step["id"])
            if not active:
                if sid == args.from_id:
                    active = True
                else:
                    continue
            res, err = runner.execute_step(step)
            print(json.dumps(res, ensure_ascii=False), flush=True)
            if err:
                print(f"HALT at {sid}: {err}", file=sys.stderr, flush=True)
                (args.out / "last_run.json").write_text(
                    json.dumps(runner.log_rows, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                (args.out / "alerts.json").write_text(
                    json.dumps(runner.alerts, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                return 2
            if args.to_id is not None and sid == args.to_id:
                break

        (args.out / "last_run.json").write_text(
            json.dumps(runner.log_rows, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (args.out / "alerts.json").write_text(
            json.dumps(runner.alerts, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return 0
    finally:
        runner.close()


if __name__ == "__main__":
    raise SystemExit(main())

