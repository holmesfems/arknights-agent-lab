"""Battle chart: the tactics only, and the pure function that decides the next action (issue #20).

A chart says in which situation who does what on which tile. It holds no pixels, no waiting in
milliseconds and no device settings; those belong to the operation layer (chart_ops.py runs the loop,
chart_device.py drives the game, chart_sim.py drives a simulator). This module must stay pure: no
device, no wall clock, no sleeping. The same observations always give the same actions.

  {
    "format": "chart/1",
    "stage": "CF-8",
    "squad": {"Saileach": {"skill": 3}},
    "steps": [
      {"id": "sail", "when": ["dp>=15"], "op": "deploy", "name": "Saileach", "pos": [4, 3], "facing": "down"},
      {"id": "sail_s3", "when": ["ready(Saileach)"], "op": "skill", "name": "Saileach"},
      {"id": "sail_out", "at": 249.2, "precision": "1F", "op": "retreat", "name": "Saileach"}
    ]
  }

Steps run in order; each one waits for its trigger:
  at         battle time in seconds           after      ["step id", delay] since that step was done
  after_enemy  ["mark name", delay] since that enemy was seen appearing (delays: seconds or "42F")
  after_match  ["scene name", delay] since the moment a recorded scene shows (scene_match.py), with `around`: the
             battle second at which to start looking for it. Read from the picture, frame by frame.
  when       conditions that must all hold    by         give up waiting after this battle time
  if         judged once, when the trigger fires; false = pass this step over (a tactical skip)
  precision  "NF": act within N game frames (30 per second) of at/after/after_enemy/after_match
             (after_match without a precision: exactly that frame)
Where to go (forward only): "next" | "stop" | {"goto": "step id"}
  else (when `if` is false, default next), on_late (when `by` passed, default stop),
  on_fail (the operation failed or missed its precision, default stop)
ops: deploy (name, pos, optional facing; summons and devices too), skill and retreat (name; pos
  only when several of that name are out), wait (only the trigger). pos is [column, row], counted from the top-left tile as [0, 0].
conditions: time dp killed life deploy_left with >= <= == != > <, and ready(name) field(name)
  done(step) skipped(step) failed(step), each with an optional leading "!".
A condition on a value that could not be read is unknown: neither true nor false, so the step waits.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from typing import Any, Iterable, Mapping

FORMAT = "chart/1"
FPS = 30  # game frames per second of battle time
FACINGS = ("right", "down", "left", "up")
EPS = 1e-6

OPS: dict[str, tuple[set[str], set[str]]] = {  # op -> (required, optional) fields
    "deploy": ({"name", "pos"}, {"facing"}),
    "skill": ({"name"}, {"pos"}),
    "retreat": ({"name"}, {"pos"}),
    "wait": (set(), set()),
}
COMMON = {"id", "op", "at", "after", "after_enemy", "after_match", "around", "when", "if", "else", "by", "on_late", "on_fail", "precision", "note"}

TRIGGERS = {"at", "after", "after_enemy", "after_match"}
NAMES = {"after": "step id", "after_enemy": "mark name", "after_match": "scene name"}

# Results of a step. Only OK counts as done; SKIPPED is a decision, the others are failures.
OK, SKIPPED, LATE = "ok", "skipped", "late"
FAILED, MISSED, INDETERMINATE = "failed", "precision_missed", "indeterminate"
OPERATION_RESULTS = (OK, FAILED, MISSED, INDETERMINATE)

NUM_RE = re.compile(r"^\s*(time|dp|killed|life|deploy_left)\s*(>=|<=|==|!=|>|<)\s*(-?\d+(?:\.\d+)?)\s*$")
CALL_RE = re.compile(r"^\s*(!?)\s*(ready|field|done|skipped|failed)\(\s*([^()]+?)\s*\)\s*$")
COMPARE = {
    ">=": lambda a, b: a >= b - EPS,
    "<=": lambda a, b: a <= b + EPS,
    "==": lambda a, b: abs(a - b) <= EPS,
    "!=": lambda a, b: abs(a - b) > EPS,
    ">": lambda a, b: a > b + EPS,
    "<": lambda a, b: a < b - EPS,
}


class ChartError(ValueError):
    """The chart is not valid. `errors` lists every problem found."""

    def __init__(self, errors: list[str]) -> None:
        super().__init__("; ".join(errors))
        self.errors = errors


# ----------------------------------------------------------------------------- data


@dataclass(frozen=True)
class Sighting:
    """An enemy that was seen appearing `ago` battle seconds ago (+- err), or that can no longer be seen."""

    ago: float = 0.0
    err: float = 0.0
    missed: bool = False


@dataclass(frozen=True)
class Observation:
    """What is known about the battle at one moment. None = could not be read."""

    time: float | None = None  # battle seconds
    time_err: float = 0.0  # the true time is within time +- time_err
    dp: int | None = None
    killed: int | None = None
    life: int | None = None
    deploy_left: int | None = None
    ready: Mapping[str, bool] = field(default_factory=dict)  # skill readiness, where known
    field_units: frozenset[str] | None = None
    in_battle: bool = True
    seen: Mapping[str, Sighting] = field(default_factory=dict)  # by mark name; absent = not yet
    matched: Mapping[str, Sighting] = field(default_factory=dict)  # by scene name; ago < 0 = before its moment
    done: Mapping[str, Sighting] = field(default_factory=dict)  # by step id: time since it was done, where known


@dataclass(frozen=True)
class Record:
    id: str
    result: str
    time: float | None = None
    reason: str | None = None


@dataclass(frozen=True)
class Progress:
    index: int = 0
    records: tuple[Record, ...] = ()
    stopped: str | None = None

    def result_of(self, step_id: str) -> Record | None:
        return next((r for r in self.records if r.id == step_id), None)


@dataclass(frozen=True)
class Decision:
    kind: str  # "act" | "wait" | "done" | "stop"
    step: Mapping[str, Any] | None = None
    reason: str | None = None
    target: float | None = None  # battle second the step aims at
    tolerance: int | None = None  # allowed error in game frames
    waiting_for: tuple[str, ...] = ()  # conditions that do not hold (or are unknown) now
    probe: str | None = None  # only the skill readiness of this unit is still missing


@dataclass(frozen=True)
class Chart:
    stage: str | None
    squad: Mapping[str, Any]
    steps: tuple[Mapping[str, Any], ...]

    def index_of(self, step_id: str) -> int:
        return next(i for i, s in enumerate(self.steps) if s["id"] == step_id)


# ----------------------------------------------------------------------------- reading a chart


def is_chart(data: Any) -> bool:
    return isinstance(data, dict) and str(data.get("format", "")).startswith("chart/")


def parse_precision(text: Any) -> int:
    m = re.fullmatch(r"([1-9]\d*)F", text) if isinstance(text, str) else None
    if m is None:
        raise ValueError(f'precision must look like "1F" or "10F", not {text!r}')
    return int(m.group(1))


def parse_delay(value: Any) -> float:
    """Seconds, or game frames as "42F"."""
    if isinstance(value, str) and re.fullmatch(r"\d+F", value):
        return int(value[:-1]) / FPS
    if not _is_num(value):
        raise ValueError(f'a delay is seconds or "42F", not {value!r}')
    return float(value)


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < float("inf")


def validate(data: dict[str, Any]) -> list[str]:
    errs: list[str] = []
    if data.get("format") != FORMAT:
        errs.append(f"format must be {FORMAT!r}")
    unknown = data.keys() - {"format", "stage", "squad", "steps", "note"}
    if unknown:
        errs.append(f"unknown chart fields {sorted(unknown)}")
    if not isinstance(data.get("squad", {}), dict):
        errs.append("squad must be an object")
    steps = data.get("steps")
    if not isinstance(steps, list) or not steps or not all(isinstance(s, dict) for s in steps):
        return errs + ["steps must be a non-empty list of objects"]

    order: dict[str, int] = {}
    for i, s in enumerate(steps):
        sid = s.get("id")
        if not isinstance(sid, str) or not sid:
            errs.append(f"step #{i}: needs an id")
        elif sid in order:
            errs.append(f"step #{i}: id {sid!r} is used twice")
        else:
            order[sid] = i

    for i, s in enumerate(steps):
        where = f"step #{i} ({s.get('id')})"
        op = s.get("op")
        if op not in OPS:
            errs.append(f"{where}: op must be one of {sorted(OPS)}")
            continue
        required, optional = OPS[op]
        if required - s.keys():
            errs.append(f"{where}: {op} needs {sorted(required - s.keys())}")
        extra = s.keys() - COMMON - required - optional
        if extra:
            errs.append(f"{where}: unknown fields {sorted(extra)} (pixels, delays and device settings do not belong in a chart)")
        if "name" in s and not (isinstance(s["name"], str) and s["name"]):
            errs.append(f"{where}: name must be text")
        pos = s.get("pos")
        if "pos" in s and not (isinstance(pos, list) and len(pos) == 2 and all(type(v) is int and v >= 0 for v in pos)):
            errs.append(f"{where}: pos must be [column, row]")
        if "facing" in s and s["facing"] not in FACINGS:
            errs.append(f"{where}: facing must be one of {list(FACINGS)}")
        if len(TRIGGERS & s.keys()) > 1:
            errs.append(f"{where}: give only one of {", ".join(sorted(TRIGGERS))}")
        for key in ("at", "by", "around"):
            if key in s and not _is_num(s[key]):
                errs.append(f"{where}: {key} must be battle seconds")
        for key in NAMES:
            if key not in s:
                continue
            a = s[key]
            try:
                if not (isinstance(a, list) and len(a) == 2 and isinstance(a[0], str) and a[0]):
                    raise ValueError("needs a name and a delay")
                parse_delay(a[1])
            except ValueError as e:
                errs.append(f'{where}: {key} must be ["{NAMES[key]}", seconds or "42F"] ({e})')
                continue
            if key == "after" and order.get(a[0], len(steps)) >= i:
                errs.append(f"{where}: after must name an earlier step, not {a[0]!r}")
        if ("after_match" in s) != ("around" in s):
            errs.append(f"{where}: after_match and around go together")
        if "after_match" in s and op == "wait":
            errs.append(f"{where}: after_match needs an operation (the picture is compared with its unit or card selected)")
        if "precision" in s:
            try:
                parse_precision(s["precision"])
            except ValueError as e:
                errs.append(f"{where}: {e}")
            if op == "wait":
                errs.append(f"{where}: precision needs an operation")
            if not TRIGGERS & s.keys():
                errs.append(f"{where}: precision needs at, after, after_enemy or after_match")
        for key in ("when", "if"):
            conds = s.get(key, [])
            if not isinstance(conds, list):
                errs.append(f"{where}: {key} must be a list of conditions")
                continue
            for c in conds:
                m = CALL_RE.match(c) if isinstance(c, str) else None
                if m is None and not (isinstance(c, str) and NUM_RE.match(c)):
                    errs.append(f"{where}: bad condition {c!r}")
                elif m and m.group(2) in ("done", "skipped", "failed") and order.get(m.group(3), len(steps)) >= i:
                    errs.append(f"{where}: {c!r} must name an earlier step")
        if "else" in s and not s.get("if"):
            errs.append(f"{where}: else needs if")
        if "on_late" in s and "by" not in s:
            errs.append(f"{where}: on_late needs by")
        for key in ("else", "on_late", "on_fail"):
            if key not in s:
                continue
            to = s[key]
            if to in ("next", "stop"):
                continue
            if not (isinstance(to, dict) and to.keys() == {"goto"}):
                errs.append(f'{where}: {key} must be "next", "stop" or {{"goto": "step id"}}')
            elif not isinstance(to["goto"], str) or order.get(to["goto"], -1) <= i:
                errs.append(f"{where}: {key} must go to a later step, not {to['goto']!r}")
    return errs


def load_chart(data: dict[str, Any]) -> Chart:
    errs = validate(data)
    if errs:
        raise ChartError(errs)
    return Chart(stage=data.get("stage"), squad=data.get("squad", {}), steps=tuple(data["steps"]))


# ----------------------------------------------------------------------------- deciding


def evaluate(cond: str, obs: Observation, progress: Progress) -> bool | None:
    """True / False, or None when the value is not known."""
    m = NUM_RE.match(cond)
    if m:
        key, op, value = m.group(1), m.group(2), float(m.group(3))
        v = getattr(obs, key)
        return None if v is None else COMPARE[op](float(v), value)
    m = CALL_RE.match(cond)
    if m is None:
        raise ValueError(f"bad condition {cond!r}")
    negate, kind, arg = m.groups()
    known: bool | None
    if kind == "ready":
        known = obs.ready.get(arg)
    elif kind == "field":
        known = None if obs.field_units is None else arg in obs.field_units
    else:
        rec = progress.result_of(arg)
        result = rec.result if rec else None
        known = {
            "done": result == OK,
            "skipped": result in (SKIPPED, LATE),
            "failed": result in (FAILED, MISSED, INDETERMINATE),
        }[kind]
    return known if known is None or not negate else not known


def evaluate_all(conds: Iterable[str], obs: Observation, progress: Progress) -> bool | None:
    vals = [evaluate(c, obs, progress) for c in conds]
    return False if False in vals else None if None in vals else True


def _leave(chart: Chart, progress: Progress, record: Record, to: Any) -> Progress:
    index = chart.index_of(to["goto"]) if isinstance(to, dict) else progress.index + 1
    stopped = f"{record.id}: {record.result}" + (f" ({record.reason})" if record.reason else "") if to == "stop" else None
    return Progress(index=progress.index if stopped else index, records=progress.records + (record,), stopped=stopped)


def timing(step: Mapping[str, Any], obs: Observation) -> Observation:
    """The observation with the clock this step is timed by: the battle time, or the time since its enemy appeared
    or since the step it follows, or since the moment of its scene."""
    if "after" in step and step["after"][0] in obs.done:
        d = obs.done[step["after"][0]]
        return replace(obs, time=d.ago, time_err=d.err)
    if "after_match" in step:
        s = obs.matched.get(step["after_match"][0])
    elif "after_enemy" in step:
        s = obs.seen.get(step["after_enemy"][0])
    else:
        return obs
    return replace(obs, time=None, time_err=0.0) if s is None or s.missed else replace(obs, time=s.ago, time_err=s.err)


def enemies(chart: Chart) -> list[str]:
    """Mark names the chart needs."""
    return sorted({s["after_enemy"][0] for s in chart.steps if "after_enemy" in s})


def scenes(chart: Chart) -> list[str]:
    """Scene names the chart needs."""
    return sorted({s["after_match"][0] for s in chart.steps if "after_match" in s})


def _target(step: Mapping[str, Any], progress: Progress, obs: Observation) -> tuple[float | None, str | None]:
    """(when to act, in the time of timing(); problem)."""
    if "at" in step:
        return float(step["at"]), None
    if "after" in step:
        ref, delay = step["after"]
        if ref in obs.done:
            return parse_delay(delay), None
        rec = progress.result_of(ref)
        if rec is None or rec.result != OK or rec.time is None:
            return None, f"after: step {ref!r} was not done at a known time"
        return rec.time + parse_delay(delay), None
    if "after_enemy" in step:
        return parse_delay(step["after_enemy"][1]), None
    if "after_match" in step:
        return parse_delay(step["after_match"][1]), None
    return None, None


def decide(chart: Chart, progress: Progress, obs: Observation) -> tuple[Decision, Progress]:
    """The next thing to do. Call settle() with the result after an "act" decision.

    Steps passed over on the way are recorded in the returned progress. Until settle() is called the
    same action is returned again, so an action can never be lost or counted as done by itself.
    """
    while True:
        if progress.stopped:
            return Decision("stop", reason=progress.stopped), progress
        if progress.index >= len(chart.steps):
            return Decision("done"), progress
        step = chart.steps[progress.index]
        if not obs.in_battle:
            return Decision("stop", step, reason=f"{step['id']}: the battle ended"), progress

        target, problem = _target(step, progress, obs)
        if problem:
            rec = Record(step["id"], FAILED, obs.time, problem)
            progress = _leave(chart, progress, rec, step.get("on_fail", "stop"))
            continue
        tol = parse_precision(step["precision"]) if "precision" in step else 0 if "after_match" in step else None
        if "by" in step and obs.time is not None and obs.time - obs.time_err > step["by"] + EPS:
            rec = Record(step["id"], LATE, obs.time, f"not triggered by {step['by']} s")
            progress = _leave(chart, progress, rec, step.get("on_late", "stop"))
            continue

        waiting: list[str] = []
        due: bool | None = True
        now = timing(step, obs)
        if "after_enemy" in step and now.time is None:
            enemy = step["after_enemy"][0]
            if enemy in obs.seen:
                rec = Record(step["id"], INDETERMINATE, obs.time, f"{enemy} was not seen appearing")
                progress = _leave(chart, progress, rec, step.get("on_fail", "stop"))
                continue
            target, due = None, None
            waiting.append(f"seen({enemy})")
        if "after_match" in step and now.time is None:
            target, due = None, None
            waiting.append(f"matched({step['after_match'][0]})")
        if target is not None:
            # With a tolerance the window opens early, but only once the time is surely inside it.
            # A picture gives the very frame, so there the window opens at the target.
            opens = target if tol is None or "after_match" in step else target - tol / FPS + now.time_err
            due = None if now.time is None else now.time >= opens - EPS
            if not due:
                waiting.append(f"time>={target:g}")
        when = {c: evaluate(c, obs, progress) for c in step.get("when", [])}
        waiting += [c for c, v in when.items() if not v]
        if due and not waiting:
            chosen = evaluate_all(step.get("if", []), obs, progress)
            if chosen is False:
                progress = _leave(chart, progress, Record(step["id"], SKIPPED, obs.time, "if"), step.get("else", "next"))
                continue
            if chosen and step["op"] == "wait":
                progress = _leave(chart, progress, Record(step["id"], OK, obs.time), "next")
                continue
            if chosen:
                return Decision("act", step, target=target, tolerance=tol), progress
            waiting = [c for c in step["if"] if evaluate(c, obs, progress) is None]
        return Decision("wait", step, target=target, tolerance=tol, waiting_for=tuple(waiting),
                        probe=_probe(waiting)), progress


def _probe(waiting: list[str]) -> str | None:
    calls = [CALL_RE.match(c) for c in waiting]
    if calls and all(m and m.group(2) == "ready" for m in calls):
        return calls[0].group(3)  # type: ignore[union-attr]
    return None


def settle(chart: Chart, progress: Progress, result: str, time: float | None = None, reason: str | None = None) -> Progress:
    """Record how the action of the current step went. Only OK moves on by default."""
    if result not in OPERATION_RESULTS:
        raise ValueError(f"result must be one of {OPERATION_RESULTS}")
    if progress.stopped or progress.index >= len(chart.steps):
        raise ValueError("no action is pending")
    step = chart.steps[progress.index]
    to = "next" if result == OK else step.get("on_fail", "stop")
    return _leave(chart, progress, Record(step["id"], result, time, reason), to)


def judge_time(target: float, tolerance: int, obs: Observation) -> str:
    """Is this moment inside the allowed window? "early" | "hit" | "missed" | "indeterminate"."""
    if obs.time is None:
        return "indeterminate"
    tol = tolerance / FPS
    lo, hi = obs.time - obs.time_err - target, obs.time + obs.time_err - target
    if hi < -tol - EPS:
        return "early"
    if lo > tol + EPS:
        return "missed"
    return "hit" if lo >= -tol - EPS and hi <= tol + EPS else "indeterminate"
