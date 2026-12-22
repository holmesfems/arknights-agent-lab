"""Play a battle chart in a deterministic simulator (issue #20).

SimOps turns chart actions into the event list of an offline model such as
experiments/2026-12-11_cc-bokusen-shokaku/battle.py: simulate(plan, until=, samples=, hz=) returning
{"frames": [...], "errors": [...]}. The model always runs from the start, so after each action the
battle is simulated again with one more event; nothing in the model has to change.

  from battle import simulate
  ops = SimOps(simulate, chart, plan={"contract": "five"}, devices={"stone": {"deploy": "Stone", "retreat": "RemoveStone"}})
  result = run_chart(chart, ops)          # ops.plan is the finished simulator plan
"""

from __future__ import annotations

from math import floor
from typing import Any, Callable, Mapping

from chart import FPS, Chart, Observation, Sighting, enemies, scenes
from chart_ops import Method, OpFailed, Ops, WaitTimeout

CHUNK_FRAMES = 10 * FPS


class SimOps(Ops):
    exact = True

    def __init__(self, simulate: Callable[..., dict[str, Any]], chart: Chart, plan: Mapping[str, Any] | None = None,
                 devices: Mapping[str, Mapping[str, str]] | None = None, until: float = 600.0,
                 appear: Mapping[str, float] | None = None, matches: Mapping[str, float] | None = None) -> None:
        """`devices` names the simulator commands for things that are not operators. `appear` gives the second at
        which each enemy of the chart's after_enemy appears in the simulator, `matches` that of each after_match scene."""
        self.appear, self.matches = dict(appear or {}), dict(matches or {})
        for what, names, known in (("appear", enemies(chart), self.appear), ("matches", scenes(chart), self.matches)):
            unknown = [n for n in names if n not in known]
            if unknown:
                raise ValueError(f"{what}: no time for {unknown}")
        self.simulate = simulate
        self.devices = devices or {}
        self.last_frame = round(until * FPS)
        loadout = {n: s["skill"] for n, s in chart.squad.items() if "skill" in s}
        self.plan: dict[str, Any] = {**(plan or {}), "events": list((plan or {}).get("events", []))}
        self.plan["loadout"] = {**self.plan.get("loadout", {}), **loadout}
        self.now = 0
        self._frames: dict[int, dict[str, Any]] = {}

    @staticmethod
    def _t(frame: int) -> float:
        return round(frame / FPS, 7)

    def _run(self, events: list[dict[str, Any]], first: int, last: int) -> dict[str, Any]:
        return self.simulate({**self.plan, "events": events}, until=self._t(last),
                             samples=[self._t(i) for i in range(first, last + 1)], hz=FPS)

    def _frame(self, i: int) -> dict[str, Any] | None:
        """The state after frame i, or None when the battle was over before it."""
        if i not in self._frames:
            last = min(i + CHUNK_FRAMES, max(i, self.last_frame))
            res = self._run(self.plan["events"], i, last)
            if res.get("errors"):
                raise RuntimeError(f"simulator: {res['errors'][0]}")
            self._frames = {round(f["t"] * FPS): f for f in res["frames"]}
        return self._frames.get(i)

    def _observation(self, i: int) -> Observation:
        f = self._frame(i)
        if f is None:
            return Observation(time=i / FPS, in_battle=False)
        units = f["units"]
        return Observation(
            time=i / FPS, dp=floor(f["dp"]), killed=f["kills"], life=f["life"], deploy_left=f["slots"],
            ready={n: not u["active"] and u["sp"] >= u["need"] - 1e-6 for n, u in units.items() if u["need"] > 0},
            field_units=frozenset(units), in_battle=f["life"] > 0,
            seen={n: Sighting(i / FPS - t) for n, t in self.appear.items() if i / FPS >= t - 1e-6},
            matched={n: Sighting((i - round(t * FPS)) / FPS) for n, t in self.matches.items()},
        )

    def observe(self) -> Observation:
        return self._observation(self.now)

    def advance(self, method: Method, stop_at: float | None, should_stop: Callable[[Observation], bool] | None,
                timeout_s: float) -> Observation:
        while True:
            if self.now >= self.last_frame:
                raise WaitTimeout
            self.now += 1
            obs = self._observation(self.now)
            if not obs.in_battle or (stop_at is not None and self.now >= stop_at * FPS - 1e-3) or (should_stop and should_stop(obs)):
                return obs

    def prepare(self, step: Mapping[str, Any], now: bool) -> Observation:
        return self.observe()

    def is_prepared(self, step: Mapping[str, Any]) -> bool:
        return True

    def _event(self, step: Mapping[str, Any]) -> dict[str, Any]:
        op, name = step["op"], step["name"]
        ev: dict[str, Any] = {"t": self._t(self.now), "op": op}
        if name in self.devices:
            if op not in self.devices[name]:
                raise OpFailed(f"the simulator has no {op} command for {name}")
            pos = step.get("pos") or next(
                (e["pos"] for e in reversed(self.plan["events"]) if e.get("value") == self.devices[name]["deploy"]), None)
            if pos is None:
                raise OpFailed(f"{name} is not on the field")
            ev.update(op="device", value=self.devices[name][op], pos=list(pos))
        else:
            ev["name"] = name
            if op == "deploy":
                ev["pos"] = list(step["pos"])
            elif op == "skill":
                if name not in self.plan["loadout"]:
                    raise OpFailed(f"squad does not say which skill {name} brings")
                ev["slot"] = self.plan["loadout"][name]
        if "facing" in step:
            ev["facing"] = step["facing"]
        return ev

    def commit(self, step: Mapping[str, Any]) -> None:
        events = self.plan["events"] + [self._event(step)]
        res = self._run(events, self.now, self.now)
        if res.get("errors"):
            raise OpFailed(str(res["errors"][0].get("reason")))
        self.plan["events"] = events
        self._frames = {}
