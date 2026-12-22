"""Operation layer for battle charts: how to get to the moment a chart asks for (issue #20).

chart.decide() says what to do next; run_chart() here moves the battle there, carries the action out
through an `Ops` implementation (chart_device.DeviceOps or chart_sim.SimOps) and records the result.
Nothing in this file is part of a chart.

Ways to move on, fastest first. For a step with a precision, the fastest one whose stopping error
still fits is used; until then the faster ones only cover the distance:
  fast    2x, then pause          normal  1x, then pause
  slow    0.2x with the unit or card selected, then pause
  frame   selected, resume and pause again after `step` game frames, read the clock, repeat. Below 1F per step
          no frame can be skipped.
For after_match the last way is used with the picture instead of the clock: stop shortly before `around`, then
step on and compare every paused screen with the templates of the scene. The action follows in the same pause.
`lead` is the number of game frames that still pass after the stop is ordered, `jitter` how much that
varies. The leads come from knowledge/ui-and-controls.md (11F / 5F / 2F for two quick taps), those
of `frame` from a live battle (120 steps of 0.5-0.9F: none went 2F); the other jitters are assumptions until measured. Override them per device with "chart_timing" in the profile:
  "chart_timing": {"normal": {"lead": 4, "jitter": 2}}
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Callable, Mapping

from chart import (
    FAILED,
    FPS,
    INDETERMINATE,
    MISSED,
    OK,
    Chart,
    Decision,
    Observation,
    Progress,
    decide,
    judge_time,
    settle,
    timing,
)

SELECT_FRAMES = 4  # game frames that may pass while selecting a unit (resume, tap, pause)
STUCK_LIMIT = 10  # advances in a row without the clock moving
BLIND_LIMIT = 12
WATCH_EARLY = 4  # game frames before `around`, on top of the clock error, at which to start looking for a scene
WATCH_LATE = 10  # and after it at which to give up
STEPS_PER_FRAME = 2  # small steps a game frame takes at most
RECORD_STEP = 0.2  # game frames per step when recording a scene: several pictures of every frame
LOST_STEPS = 6  # small steps without recognising a scene that was recognised before


@dataclass(frozen=True)
class Method:
    name: str
    lead: float
    jitter: float
    needs_selection: bool = False
    pulse: bool = False  # one small step at a time
    step: float = 0.0  # its length in game frames; keep it below 1


METHODS = (
    Method("fast", 11, 6),
    Method("normal", 5, 4),
    Method("slow", 2, 1.5, needs_selection=True),
    Method("frame", 0.8, 0.2, needs_selection=True, pulse=True, step=0.8),
)
EXACT = Method("exact", 0, 0)


class OpFailed(Exception):
    """The operation did not work, or could not be confirmed."""


class WaitTimeout(Exception):
    """The awaited situation did not come within the real-time limit."""


class Ops:
    """What run_chart needs. Every call starts and ends with the battle paused."""

    exact = False  # True: can stop at any frame, no method needed (simulators)

    def observe(self) -> Observation:
        raise NotImplementedError

    def advance(self, method: Method, stop_at: float | None, should_stop: Callable[[Observation], bool] | None,
                timeout_s: float) -> Observation:
        """Let the battle run until battle time `stop_at` or `should_stop(observation)`, then pause."""
        raise NotImplementedError

    def prepare(self, step: Mapping[str, Any], now: bool) -> Observation:
        """Select the unit or card. `now`: the action follows at once, so the card must be ready."""
        raise NotImplementedError

    def look(self, step: Mapping[str, Any]) -> Observation:
        """observe() with the step prepared, plus `matched`: the scene of the step, if the picture shows it."""
        raise NotImplementedError

    def knows(self, step: Mapping[str, Any]) -> bool:
        """Are there templates for the scene of the step?"""
        raise NotImplementedError

    def record(self, step: Mapping[str, Any], method: Method, steps: int) -> None:
        """Save the picture after each of so many small steps, to make a scene from."""
        raise NotImplementedError

    def is_prepared(self, step: Mapping[str, Any]) -> bool:
        raise NotImplementedError

    def commit(self, step: Mapping[str, Any]) -> None:
        """Do the prepared action while paused; raise OpFailed unless its effect was seen."""
        raise NotImplementedError

    def release(self) -> None:
        """Drop the selection, if any."""


def methods_from_profile(profile: Mapping[str, Any] | None) -> tuple[Method, ...]:
    over = (profile or {}).get("chart_timing", {})
    unknown = {k for k in over if not k.startswith("_")} - {m.name for m in METHODS}
    if unknown:
        raise ValueError(f"chart_timing: unknown methods {sorted(unknown)}")
    return tuple(replace(m, **over.get(m.name, {})) for m in METHODS)


def choose_method(remaining: float, tolerance: float, clock_err: float = 0.0,
                  methods: tuple[Method, ...] = METHODS) -> tuple[Method, float]:
    """(method, frames to run before ordering the stop) for a target `remaining` frames away."""
    for m, following in zip(methods, methods[1:]):
        overshoot = max(0.0, m.lead - remaining)
        if overshoot + m.jitter + clock_err <= tolerance:
            return m, max(0.0, remaining - m.lead)
        select = SELECT_FRAMES if following.needs_selection and not m.needs_selection else 0
        run = remaining - (m.lead + m.jitter + clock_err + select + following.lead)
        if run > 0:
            return m, run
    return methods[-1], 0.0


def run_chart(chart: Chart, ops: Ops, methods: tuple[Method, ...] = METHODS, cruise: str = "normal",
              timeout_s: float = 60.0, record: int = 0) -> dict[str, Any]:
    """Play the chart. Returns {"status": "done" | "stopped", "steps": [...], ...}.

    `cruise` is the method for waits without a precision. `timeout_s` limits each wait in real time,
    on top of the time the battle itself needs to reach the target. `record`: at the first after_match step
    whose scene is unknown, save the pictures of so many small steps (Ops.record) and stop there.
    """
    by_name = {m.name: m for m in methods}
    progress = Progress()
    details: dict[str, dict[str, Any]] = {}
    used: list[str] = []
    stuck = 0
    blind = 0  # small steps taken because the clock could not be read well enough at this frame
    watch: dict[str, int] = {}  # looking for a scene: small steps taken, limit, steps since it was last recognised
    obs = ops.observe()

    def finish(status: str, reason: str | None = None) -> dict[str, Any]:
        steps = []
        for r in progress.records:
            row = {"id": r.id, "result": r.result, "time": None if r.time is None else round(r.time, 3)}
            if r.reason:
                row["reason"] = r.reason
            steps.append({**row, **details.get(r.id, {})})
        out: dict[str, Any] = {"status": status, "stage": chart.stage, "steps": steps, "last": _observed(obs)}
        if reason:
            out["reason"] = reason
        return out

    def close(d: Decision, result: str, at: Observation, reason: str | None = None, performed: bool = False) -> None:
        nonlocal progress, used, stuck, blind
        assert d.step is not None
        row: dict[str, Any] = {"op": d.step["op"], "performed": performed, "methods": used}
        if "name" in d.step:
            row["name"] = d.step["name"]
        if timing(d.step, at) is not at:
            row["since"] = next(d.step[k] for k in ("after_enemy", "after_match", "after") if k in d.step)[0]  # target counts from there
        if d.target is not None:
            row["target"] = round(d.target, 3)
            clock = timing(d.step, at)
            if clock.time is not None:
                row["error_frames"] = round((clock.time - d.target) * FPS, 2)
                row["error_uncertainty_frames"] = round(clock.time_err * FPS, 2)
        if d.tolerance is not None:
            row["tolerance_frames"] = d.tolerance
        details[d.step["id"]] = row
        progress = settle(chart, progress, result, at.time, reason)
        used, stuck, blind = [], 0, 0
        watch.clear()

    def approach(d: Decision) -> bool:
        """One move towards the scene of the step. True: it was recorded, the run is over."""
        nonlocal obs
        step = d.step
        assert step is not None
        name, frame = step["after_match"][0], methods[-1]
        seen = obs.matched.get(name)
        if seen is not None and d.target is not None and (seen.ago - d.target) * FPS > (d.tolerance or 0) + 1e-3:
            close(d, MISSED, obs, f"still waiting for {', '.join(d.waiting_for)}")
            return False
        recording = record > 0 and not ops.knows(step)
        if not watch:
            if obs.time is None:
                close(d, INDETERMINATE, obs, "the battle clock cannot be read")
                return False
            err = obs.time_err * FPS
            remaining = (step["around"] - obs.time) * FPS
            if remaining < -err - WATCH_LATE:
                close(d, MISSED, obs, f"already {-remaining:.0f}F past `around`")
                return False
            for m in methods:
                run = remaining - err - WATCH_EARLY * (3 if recording else 1) - SELECT_FRAMES - m.lead - m.jitter
                if not m.needs_selection and run > 0:
                    ops.release()
                    if not used or used[-1] != m.name:
                        used.append(m.name)
                    obs = ops.advance(m, obs.time + run / FPS, None, timeout_s + remaining / FPS * 1.5)
                    return False
            if not ops.is_prepared(step):
                ops.release()
                ops.prepare(step, now=False)
            if recording:
                ops.record(step, replace(frame, step=RECORD_STEP), record)
                return True
            used.append("picture")
            watch.update(steps=0, limit=round((max(0.0, remaining) + err + WATCH_LATE) * STEPS_PER_FRAME), unseen=0, found=0)
        else:
            ops.advance(frame, None, None, timeout_s)
            watch["steps"] += 1
        obs = ops.look(step)
        if name in obs.matched:
            watch.update(unseen=0, found=1)
            return False
        watch["unseen"] += 1
        if watch["unseen"] > LOST_STEPS if watch["found"] else watch["steps"] >= watch["limit"]:
            close(d, INDETERMINATE, obs, f"the scene {name} was " + ("lost" if watch["found"] else "not recognised") + "; not carried out")
        return False

    while True:
        before = progress.index
        d, progress = decide(chart, progress, obs)
        if progress.index != before:
            used, stuck, blind = [], 0, 0
            watch.clear()
        if d.kind == "done":
            return finish("done")
        if d.kind == "stop":
            return finish("stopped", d.reason)
        assert d.step is not None
        try:
            if d.kind == "act":
                if not ops.is_prepared(d.step):
                    obs = ops.prepare(d.step, now=True)
                result, obs, reason, performed = _act(d, ops, obs)
                close(d, result, obs, reason, performed)
                if result != OK:
                    ops.release()
                obs = ops.observe()
                continue

            if "after_match" in d.step and not ops.exact:
                if approach(d):
                    return finish("stopped", f"{d.step['id']}: the scene was recorded")
                continue
            step, now = d.step, timing(d.step, obs)
            if d.target is not None and now.time is None:
                close(d, FAILED if d.tolerance is None else INDETERMINATE, obs, "the battle clock cannot be read")
                continue
            if d.target is not None and d.tolerance is not None:
                if judge_time(d.target, d.tolerance, now) == "missed":
                    close(d, MISSED, obs, f"still waiting for {', '.join(d.waiting_for)}")
                    continue
                remaining = (d.target - now.time) * FPS  # type: ignore[operator]
                should_stop = None
                if ops.exact:
                    method, run = EXACT, max(1.0, remaining)
                elif methods[-1].jitter + now.time_err * FPS <= d.tolerance:
                    method, run = choose_method(remaining, d.tolerance, now.time_err * FPS, methods)
                else:
                    # The clock is too coarse. Every stop would make it worse, so run on without one: a mark or
                    # the cost bar may set it right on the way.
                    method = methods[0]
                    run = remaining - d.tolerance - method.lead - method.jitter - now.time_err * FPS
                    if run <= 0 and blind < BLIND_LIMIT:
                        # Some frames of the bar cannot be told apart; the next ones may be readable.
                        blind += 1
                        method, run = methods[-1], 1.0
                    elif run <= 0:
                        close(d, INDETERMINATE, obs, f"the clock is only known within {now.time_err * FPS:.1f}F; not carried out")
                        continue

                    def should_stop(o: Observation, need: float = d.tolerance - methods[-1].jitter) -> bool:
                        o = timing(step, o)
                        return o.time is not None and o.time_err * FPS <= need
                stop_at: float | None = now.time + run / FPS  # type: ignore[operator]
                if now is not obs:  # the operation layer only knows the battle time
                    should_stop, stop_at = _until(step, stop_at, should_stop), None
                select: Mapping[str, Any] | None = d.step
            else:
                method = EXACT if ops.exact else by_name["slow" if d.probe else cruise]
                stop_at = None
                key = (d.step["id"], d.probe)
                select = {"op": "skill", "name": d.probe} if d.probe else None
                if d.probe == d.step.get("name"):
                    select = d.step

                def should_stop(o: Observation) -> bool:
                    n, _ = decide(chart, progress, o)
                    if n.kind == "wait" and n.step is step and n.target is not None and n.tolerance is not None and not ops.exact:
                        # The enemy has just appeared: run on, a stop would only blur the moment.
                        t = timing(step, o)
                        if methods[-1].jitter + t.time_err * FPS > n.tolerance:
                            return True
                        m, run = choose_method((n.target - t.time) * FPS, n.tolerance, t.time_err * FPS, methods)  # type: ignore[operator]
                        return m.needs_selection or run <= 0
                    return n.kind != "wait" or n.step is None or (n.step["id"], n.probe) != key

            if method.needs_selection:
                assert select is not None
                if not ops.is_prepared(select):
                    ops.release()
                    obs = ops.prepare(select, now=False)
                    continue
            else:
                ops.release()
            if not used or used[-1] != method.name:
                used.append(method.name)
            started = obs.time
            need = max(0.0, (d.target or 0.0) - (now.time or 0.0)) if d.target is not None else 0.0
            obs = ops.advance(method, stop_at, should_stop, timeout_s + need * (6 if method.needs_selection else 1.5))
            stuck = stuck + 1 if started is not None and obs.time == started else 0
            if stuck >= STUCK_LIMIT:
                raise OpFailed("the battle clock does not move")
        except OpFailed as e:
            obs = ops.observe()
            close(d, FAILED, obs, str(e))
            ops.release()
        except WaitTimeout:
            return finish("stopped", f"{d.step['id']}: timed out waiting for {', '.join(d.waiting_for)}")


def _until(step: Mapping[str, Any], stop_at: float, also: Callable[[Observation], bool] | None) -> Callable[[Observation], bool]:
    def stop(o: Observation) -> bool:
        t = timing(step, o).time
        return t is None or t >= stop_at - 1e-6 or (also is not None and also(o))

    return stop


def _shift(obs: Observation, moved: float) -> Observation:
    """The middle of a moment that lasted `moved` seconds from obs on."""
    half = moved / 2
    return replace(obs, time=None if obs.time is None else obs.time + half, time_err=obs.time_err + half,
                   seen={k: s if s.missed else replace(s, ago=s.ago + half, err=s.err + half) for k, s in obs.seen.items()},
                   matched={k: replace(s, ago=s.ago + half, err=s.err + half) for k, s in obs.matched.items()} if moved * FPS > 0.5 else obs.matched,
                   done={k: replace(s, ago=s.ago + half, err=s.err + half) for k, s in obs.done.items()})


def _act(d: Decision, ops: Ops, obs: Observation) -> tuple[str, Observation, str | None, bool]:
    """(result, moment of the action, reason, whether the input was sent)."""
    assert d.step is not None
    precise = d.target is not None and d.tolerance is not None
    if precise:
        reason = _miss_reason(judge_time(d.target, d.tolerance, timing(d.step, obs)), timing(d.step, obs))  # type: ignore[arg-type]
        if reason:
            return reason[0], obs, reason[1] + "; not carried out", False
    ops.commit(d.step)
    after = ops.observe()
    # The picture is only comparable while the unit is selected; after the action the battle clock must do.
    began, ended = (obs.time, after.time) if "after_match" in d.step else (timing(d.step, obs).time, timing(d.step, after).time)
    if began is None or ended is None:
        return (INDETERMINATE, replace(obs, time=None), "the battle clock cannot be read after the action", True) if precise \
            else (OK, obs, None, True)
    moved = max(0.0, ended - began)  # normally 0: the action is done while paused
    moment = _shift(obs, moved)
    if precise:
        reason = _miss_reason(judge_time(d.target, d.tolerance, timing(d.step, moment)), timing(d.step, moment))  # type: ignore[arg-type]
        if reason:
            return reason[0], moment, reason[1], True
    return OK, moment, None, True


def _miss_reason(verdict: str, obs: Observation) -> tuple[str, str] | None:
    if verdict == "hit":
        return None
    if verdict == "indeterminate":
        return INDETERMINATE, f"the clock is only known within {obs.time_err * FPS:.1f}F"
    return MISSED, "outside the allowed window"


def _observed(obs: Observation) -> dict[str, Any]:
    return {k: getattr(obs, k) for k in ("time", "dp", "killed", "life", "deploy_left", "in_battle")}
