"""Battle time without the cost bar as the master (cost recovery changes with contracts and operators).

  1. RunClock   counts how long the battle was really running, frame by frame: paused 0, 1x 1, 2x 2,
                card or unit selected 0.2. Works in every stage; drifts a few milliseconds per pause.
  2. SpawnMarks sets the clock right when an enemy appears on a known spawn tile at a known time.
  3. BarClock   counts exact frames from the cost bar, at the recovery speed the stage and the units give,
                only while the bar is seen to move at that speed.

Marks are learned from recordings of ak_recorder.py (battle.mp4 + battle.frames.csv). Use two or more
recordings: only appearances at the same time in all of them are kept, which drops enemies that wait for
kills, and effects of single runs.

  python scripts/battle_clock.py --profile P learn --video a/battle.mp4 --video b/battle.mp4 \
      --box gate:785,530,935,660 --out marks.json
  python scripts/battle_clock.py --profile P replay --video c/battle.mp4 --marks marks.json
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator, Mapping, Sequence

import cv2
import numpy as np

from cv_files import read_image

FPS = 30
RATES = {"1x": 1.0, "2x": 2.0, "slow": 0.2}
START_ERR = 0.1
# Every pause and resume is seen up to a frame early or late: a small bias and a random part, in s, from 6
# recordings of CC 920 (0.4 to 0.9 s too much after 160 pauses, 0.35 s within 30). STOP_LAG is taken off for
# every pause; it was fitted on three of the recordings and checked on the other three.
STOP_LAG = 0.003
STOP_BIAS, STOP_NOISE = 0.004, 0.025
HIDDEN_MAX = 1.0  # s without a readable pause button before the time is given up
LOUD = 12.0  # mean grey difference from the empty tile that counts as "something is there"
QUIET_BEFORE = 1.0  # game s the tile must have been empty before an appearance
SAMPLE_GAP = 0.25  # game s between two looks at a tile; more, and the moment in between was not seen
MARK_SLACK = 0.15
SIGHT_ERR = 0.03  # s, how much the first visible frame of the same enemy varies


def game_rate(state: Mapping[str, Any]) -> float | None:
    """Game seconds per real second. None: not a battle screen (or covered by an effect)."""
    scene = state.get("scene")
    if scene == "battle_paused":
        return 0.0
    if scene != "battle_running":
        return None
    # The speed icon fades while something is selected, so an unreadable icon means slow motion.
    return RATES.get(state.get("speed") or "slow", 0.2)


class RunClock:
    """Adds up the real running time. `raw` starts at 0 with the first reading."""

    def __init__(self) -> None:
        self.raw = 0.0
        self.lost = False
        self._at: float | None = None
        self._rate = 0.0
        self._hidden = 0.0
        self.stops = 0.0
        self.var = 0.0

    @property
    def started(self) -> bool:
        return self._at is not None

    def drift(self, stops0: float = 0.0, var0: float = 0.0) -> float:
        """How far `raw` may have gone wrong since the moment with these counts."""
        n = self.stops - stops0
        return n * STOP_BIAS + n ** 0.5 * STOP_NOISE + 2 * max(0.0, self.var - var0) ** 0.5

    def touch(self, now: float) -> None:
        """Nothing changed until `now`. Call right before an input that changes the speed."""
        if self._at is not None:
            self.raw += self._rate * max(0.0, now - self._at)
            self._at = now

    def update(self, now: float, rate: float | None) -> None:
        if self._at is None:
            if rate is not None:
                self._at, self._rate = now, rate
            return
        before = self.raw
        dt = max(0.0, now - self._at)
        if rate is None:
            self._hidden += dt
            self.lost = self.lost or self._hidden > HIDDEN_MAX
            rate = self._rate
        else:
            self._hidden = 0.0
        self.raw += (self._rate + rate) / 2 * dt
        self.var += ((rate - self._rate) * dt) ** 2 / 12
        if (rate == 0) != (self._rate == 0):
            self.stops += 0.5
            if rate == 0:
                self.raw = max(before, self.raw - STOP_LAG)
        self._at, self._rate = now, rate

    def add_unseen(self, seconds: float, err: float) -> None:
        """The battle ran for about this long between two readings that both showed it paused."""
        self.raw += seconds
        self.var += (err / 2) ** 2
        self.stops += 1


class BarClock:
    """Battle time from the cost bar, at any known recovery speed.

    The bar fills once per recovered cost. How long that takes depends on the stage or contract (`recovery`, 1 =
    normal), on units on the field (set_scale) and on the sign of the cost: below zero it runs at `negative` of the
    speed. Progress is added up and turned into seconds piece by piece, with a knot wherever the speed changes.
    If the bar does not move as predicted, the speeds are wrong and the bar is given up (`broken`).
    """

    WINDOW = 4.0
    VERIFY = 2.0
    TOLERANCE = 6.0  # frames the bar may gain or lose against the running time within WINDOW
    JUMP = 3.0  # frames a single reading may be off after the battle ran on

    def __init__(self, px_per_tick: float, frame_exact: bool = False, px_err: float = 1.0, recovery: float = 1.0,
                 negative: float = 0.5, px0: float = 0.0, px_max: float | None = None) -> None:
        """`px_per_tick`: pixels per frame at normal recovery. `px0`: width that means empty; negative when the
        first pixels are hidden. From `px_max` on the end is hidden. No reading where more than a frame is hidden."""
        self.full, self.px0, self.px_max = px_per_tick * FPS, px0, px_max
        self.exact = frame_exact
        # Calibrated: half a pixel of rounding (the bar has no soft edge) and about as much in px0.
        self.px_err = min(px_err, 1.1) if frame_exact else px_err
        self.recovery, self.negative = recovery, negative
        self.scale = 1.0
        self.broken = False
        self.segment = 0  # times of different segments cannot be compared
        self.time = 0.0  # seconds, within the segment
        self.dev = 0.0  # time - raw at the last reading
        self.overrun = 0.0  # when broken: seconds the bar had gone wrong before that was noticed
        self._neg = False
        self._restart()

    def _restart(self) -> None:
        self._raw: float | None = None
        self._q = 0.0  # recovered cost
        self._anchor = (0.0, 0.0)  # (recovered cost, seconds) of the last knot
        self._before: tuple[tuple[float, float], bool, float] | None = None  # to undo a sign change seen only once
        self._var = 0.0
        self._first = 0.0
        self._log: deque[tuple[float, float, float]] = deque()

    def stop(self) -> None:
        """The bar stands still (cost 99) or could not be followed: start over."""
        if self._raw is not None:
            self.segment += 1
            self._restart()

    @property
    def rate(self) -> float:
        return self.recovery * self.scale * (self.negative if self._neg else 1.0)

    @property
    def err(self) -> float:
        """Frames."""
        e = self.px_err / (self.full * self.rate) * FPS + 2.5 * self._var ** 0.5
        if self.exact:
            return 0.0 if e < 0.5 else e  # less than half a frame: the frame is certain
        return e + 0.5

    @property
    def var(self) -> float:
        return self._var

    @property
    def read_at(self) -> float | None:
        """The running time at the last reading."""
        return self._raw

    def err_since(self, var0: float) -> float:
        """Frames, for the time between two readings: px0 cancels out, and so does what was wrong before."""
        if self.err == 0:
            return 0.0
        return 1.0 / (self.full * self.rate) * FPS + (0.0 if self.exact else 1.0) + 2.5 * max(0.0, self._var - var0) ** 0.5

    def _at(self, q: float) -> float:
        return self._anchor[1] + (q - self._anchor[0]) / self.rate

    def _knot(self, q: float, neg: bool, scale: float) -> None:
        old, t = self.rate, self._at(q)
        if q != round(q):  # not at a wrap: the same reading error counts at two speeds
            f = round(t * FPS) / FPS
            if self.exact and self.segment == 0 and self.err == 0:  # the frame is certain, so is the progress
                q, t = q + (f - t) * old, f
                self._neg, self.scale, self._var = neg, scale, 0.0
            else:
                self._neg, self.scale = neg, scale
                self._var += (self.px_err / self.full * abs(1 / old - 1 / self.rate) * FPS) ** 2 / 3
        self._neg, self.scale = neg, scale
        self._anchor = (q, t)

    def set_scale(self, scale: float) -> None:
        """Units on the field that change the recovery came or went."""
        if scale != self.scale:
            self._knot(self._q, self._neg, scale)
            self._before = None

    def update(self, width: float | None, raw: float, cost: int | None = None, start: float = 0.0,
               stops: float = 0.0) -> float | None:
        """Seconds within the segment; None while the bar is unreadable or not verified yet.

        `start`: about the battle second of the first reading. Segment 0 counts from the start of the battle.
        `stops`: pauses so far; each makes `raw` a little less certain.
        """
        if cost == 99:
            self.stop()
            return None
        if width is None or self.broken:
            return None
        tick = self.full * self.rate / FPS
        if width <= 0 and self.px0 < 0:
            if 0.5 - self.px0 >= tick:
                return None
            width = self.px0  # only the first frame hides everything
        if self.px_max is not None and width >= self.px_max and self.full + self.px0 - self.px_max + 0.5 >= tick:
            return None
        part = min(0.9999, max(0.0, (width - self.px0) / self.full))
        neg = self._neg if cost is None else cost < 0
        if self._raw is None:
            self._neg = neg
            guess = start * self.rate if self.segment == 0 else part
            self._first = raw
        else:
            ran = raw - self._raw
            if ran > 1.0:  # may have stood still meanwhile
                self.stop()
                return self.update(width, raw, cost, start, stops)
            guess = self._q + ran * self.rate
        q = max(0.0, guess + (part - guess + 0.5) % 1.0 - 0.5)
        if self._raw is not None:
            # Late frames make the bar stand still and then catch up, so any recent lead or lag will do.
            allowed = 1 + min(self.JUMP, (raw - self._raw) * FPS) + 2 * self.px_err / (self.full * self.rate) * FPS
            now = self._at(q) - raw
            if min(abs(now - d) for _, d, _ in self._log) * FPS > allowed:
                return None  # an effect over the bar: a wrong speed shows as a drift, not as a jump
        if self._raw is not None:
            if self._before is not None and neg == self._before[1]:
                self._anchor, self._neg, self._var = self._before  # a single misread sign
                self._before = None
            elif neg != self._neg:
                keep = (self._anchor, self._neg, self._var)
                wrap = float(np.floor(q))
                ran = (raw - self._raw) * FPS
                if self._neg and wrap > self._q:
                    self._knot(wrap, neg, self.scale)
                elif ran < 0.01:
                    self._knot(self._q, neg, self.scale)
                else:  # somewhere between the two readings
                    old = self.rate
                    self._anchor = ((self._q + q) / 2, self._at((self._q + q) / 2))
                    self._neg = neg
                    self._var += (min(ran, FPS) * abs(1 - old / self.rate)) ** 2 / 12
                    self._var += (self.px_err / self.full * abs(1 / old - 1 / self.rate) * FPS) ** 2 / 3
                self._before = keep
            else:
                self._before = None
        self._q, self._raw = q, raw
        self.time = self._at(q)
        if self.exact and self.segment == 0 and self.err == 0:
            self.time = round(self.time * FPS) / FPS
        self.dev = self.time - raw
        self._log.append((raw, self.dev, stops))
        while len(self._log) > 1 and raw - self._log[1][0] >= self.WINDOW:
            self._log.popleft()
        devs = [d for _, d, _ in self._log]
        n = stops - self._log[0][2]
        shaky = (n * STOP_BIAS + 2 * n ** 0.5 * STOP_NOISE) * FPS
        if (max(devs) - min(devs)) * FPS > self.TOLERANCE + 2 * self.err + shaky:
            self.broken = True
            self.overrun = devs[-1] - devs[0]
            return None
        return self.time if raw - self._first >= self.VERIFY else None


@dataclass
class _Tile:
    """What has been seen on one spawn tile, in raw seconds."""

    quiet_from: float | None = None
    last: float | None = None
    samples: int = 0
    loud_at: float | None = None

    def look(self, raw: float, energy: float, loud: float) -> tuple[float, float] | None:
        """(last empty moment, now) when something has just appeared."""
        gap = None if self.last is None else raw - self.last
        if gap is not None and gap > SAMPLE_GAP:
            self.quiet_from, self.samples = None, 0
        seen = None
        if energy > loud:
            rested = self.loud_at is None or (self.last is not None and self.last - self.loud_at >= QUIET_BEFORE - SAMPLE_GAP)
            if self.quiet_from is not None and self.samples >= 3 and rested:
                seen = (self.last, raw)
            self.quiet_from, self.samples, self.loud_at = None, 0, raw
        else:
            if self.quiet_from is None:
                self.quiet_from = raw
            self.samples += 1
        self.last = raw
        return seen  # type: ignore[return-value]


class SpawnMarks:
    """Known appearances of enemies.

      {"ref_size": [1600, 900],
       "boxes": {"gate": {"box": [x0, y0, x1, y1], "background": "marks_gate.png"}},
       "events": [{"box": "gate", "t": 14.2, "use": true, "err": 0.05, "name": "gate@14.2"}, ...]}

    `name` is what a chart's after_enemy refers to; rename it as you like.

    Events with "use": false are not used to set the clock, but make a nearby mark ambiguous.
    """

    def __init__(self, data: Mapping[str, Any], folder: Path | str = ".", backgrounds: Mapping[str, np.ndarray] | None = None) -> None:
        self.ref_size = tuple(data.get("ref_size", (1600, 900)))
        self.boxes = {k: tuple(v["box"]) for k, v in data["boxes"].items()}
        self.loud = {k: float(v.get("loud", LOUD)) for k, v in data["boxes"].items()}
        self.events = sorted(data["events"], key=lambda e: e["t"])
        for e in self.events:
            if e["box"] not in self.boxes:
                raise ValueError(f"marks: unknown box {e['box']}")
        self.background: dict[str, np.ndarray] = dict(backgrounds or {})
        for k, v in data["boxes"].items():
            if k not in self.background:
                img = read_image(Path(folder) / v["background"], cv2.IMREAD_GRAYSCALE)
                if img is None:
                    raise ValueError(f"marks: cannot read the background of {k}")
                self.background[k] = img
        self.tiles = {k: _Tile() for k in self.boxes}
        self._judged: set[int] = set()
        self.misses = 0
        names = [e["name"] for e in self.events if "name" in e]
        if len(names) != len(set(names)):
            raise ValueError("marks: names must be unique")
        self.names = set(names)
        self.sighted: dict[str, tuple[float, float]] = {}  # name -> (raw second it appeared, uncertainty)
        self.missed: set[str] = set()

    def energies(self, frame_rgb: np.ndarray) -> dict[str, float]:
        out = {}
        for k, box in self.boxes.items():
            p = tile_patch(frame_rgb, box, self.ref_size)
            out[k] = float(np.abs(p.astype(np.int16) - self.background[k]).mean())
        return out

    def look(self, energies: Mapping[str, float], raw: float, time: float, err: float) -> tuple[float, float, int] | None:
        """(correct time now, its uncertainty, event) if a mark was just seen."""
        hit = None
        for k, e in energies.items():
            seen = self.tiles[k].look(raw, e, self.loud[k])
            if seen is None:
                continue
            gap = seen[1] - seen[0]
            near = [i for i, ev in enumerate(self.events) if ev["box"] == k and abs(ev["t"] - time) <= err + MARK_SLACK]
            if len(near) == 1 and near[0] not in self._judged and "name" in self.events[near[0]]:
                self.sighted[self.events[near[0]]["name"]] = (seen[1] - max(0.0, gap / 2 - 0.5 / FPS), gap / 2 + SIGHT_ERR)
            if len(near) == 1 and near[0] not in self._judged and self.events[near[0]].get("use", True):
                # Learned times are those of the first frame, at 30 fps, that shows the enemy.
                ev = self.events[near[0]]
                hit = (ev["t"] + max(0.0, gap / 2 - 0.5 / FPS), gap / 2 + 0.07 + ev.get("err", 0.0), near[0])
                self._judged.add(near[0])
                self.misses = 0
        for i, ev in enumerate(self.events):
            if i in self._judged or time < ev["t"] + err + 2 * MARK_SLACK:
                continue
            self._judged.add(i)
            if "name" in ev and ev["name"] not in self.sighted:
                self.missed.add(ev["name"])
            q = self.tiles[ev["box"]].quiet_from
            if ev.get("use", True) and q is not None and time - (raw - q) <= ev["t"] - err - MARK_SLACK:
                self.misses += 1  # the tile was watched all the time and stayed empty
        return hit


def tile_patch(frame_rgb: np.ndarray, box: Sequence[float], ref_size: Sequence[int]) -> np.ndarray:
    h, w = frame_rgb.shape[:2]
    sx, sy = w / ref_size[0], h / ref_size[1]
    x0, y0, x1, y1 = box
    crop = frame_rgb[round(y0 * sy):round(y1 * sy), round(x0 * sx):round(x1 * sx), :3]
    small = cv2.resize(crop, (round((x1 - x0) / 2), round((y1 - y0) / 2)), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)


@dataclass
class BattleClock:
    """The three sources together. `read()` gives (seconds or None, uncertainty in seconds)."""

    start: float = 0.0
    start_err: float = START_ERR
    bar: BarClock | None = None
    marks: SpawnMarks | None = None
    run: RunClock = field(default_factory=RunClock)
    fixes: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._offset = self.start
        self._base = self.start_err
        self._stops0 = self._var0 = 0.0
        self.reason: str | None = None
        # name -> (raw second, uncertainty, stops and var of the run clock then, (bar segment, bar second, bar var))
        self._sights: dict[str, tuple[float, float, float, float, tuple[int, float, float] | None]] = {}
        self._done: dict[str, tuple[float, float, float, float, tuple[int, float, float] | None]] = {}
        self._on_bar = False
        self._bar_at: tuple[int, float, float] | None = None  # (segment, battle second - bar second, uncertainty)

    @property
    def lost(self) -> bool:
        return self.reason is not None

    @property
    def time(self) -> float:
        return self.run.raw + self._offset

    @property
    def err(self) -> float:
        return self._base + self.run.drift(self._stops0, self._var0)

    def _set(self, time: float, err: float) -> None:
        self._offset, self._base = time - self.run.raw, err
        self._stops0, self._var0 = self.run.stops, self.run.var

    def touch(self, now: float) -> None:
        self.run.touch(now)

    def update(self, now: float, state: Mapping[str, Any], energies: Mapping[str, float] | None = None) -> None:
        """One reading of the screen. `energies` only from a running battle with nothing selected."""
        rate = game_rate(state)
        self.run.update(now, rate)
        if self.run.lost and not self.lost:
            self.reason = "the battle screen was hidden too long"
        if self.lost:
            return
        if self.marks and energies:
            hit = self.marks.look(energies, self.run.raw, self.time, self.err)
            for name, (raw, err) in self.marks.sighted.items():
                if name not in self._sights:
                    self._sights[name] = self._moment(raw, err)
            if self.marks.misses >= 2:
                self.reason = "two marked enemies in a row did not appear when expected"
                return
            if hit and hit[1] < self.err:
                self.fixes.append({"mark": self.marks.events[hit[2]]["t"], "moved": round(hit[0] - self.time, 3)})
                self._set(hit[0], hit[1])
                self._bar_at = None  # the bar goes on from here
        if self.bar is not None and rate is not None:
            self._use_bar(self.bar, state)

    def _use_bar(self, bar: BarClock, state: Mapping[str, Any]) -> None:
        was_broken = bar.broken
        t = bar.update(state.get("bar_width"), self.run.raw, state.get("cost"), self.start, self.run.stops)
        if bar.broken and not was_broken and self._on_bar:
            self._set(self.time - bar.overrun, self.err + 0.05)
        if t is None:
            self._on_bar = self._on_bar and not bar.broken and self._bar_at is not None and self._bar_at[0] == bar.segment
            return
        if self._bar_at is None or self._bar_at[0] != bar.segment:
            # Counted from an empty bar at the start of the battle, the bar gives the time itself. So does the
            # second of the bar at normal speed. Otherwise it only carries on from what is known now.
            whole = bar.segment == 0 and (self.start == 0 or bar.rate == 1) and not self.fixes
            if whole and abs(t - self.time) <= self.err + bar.err / FPS + 1 / FPS:
                self._bar_at = (bar.segment, 0.0, 0.0)
            else:
                self._bar_at = (bar.segment, self.time - t, self.err)
        self._on_bar = True
        self._set(max(0.0, t + self._bar_at[1]), self._bar_at[2] + bar.err / FPS)

    def read(self) -> tuple[float | None, float]:
        if self.lost or not self.run.started:
            return None, 0.0
        return self.time, self.err


    def _moment(self, raw: float, err: float) -> tuple[float, float, float, float, tuple[int, float, float] | None]:
        then = (self.bar.segment, raw + self.bar.dev, self.bar.var) if self._on_bar and self.bar else None
        return raw, err + (self._stale() if then else 0.0), self.run.stops, self.run.var, then

    def _stale(self) -> float:
        """What the battle time lost since the bar was last read."""
        if self.bar is None or self.bar.read_at == self.run.raw:
            return 0.0
        return self.run.drift(self._stops0, self._var0) + 0.5 / FPS

    def note(self, name: str) -> None:
        """Something was done now; since() counts from here."""
        self._done[name] = self._moment(self.run.raw, 0.0 if self._on_bar else 1.0 / FPS)

    def _ago(self, moment: tuple[float, float, float, float, tuple[int, float, float] | None]) -> tuple[float, float]:
        raw, err, stops, var, then = moment
        ago, drift = self.run.raw - raw, self.run.drift(stops, var)
        if then is not None and self._on_bar and self.bar is not None and then[0] == self.bar.segment:
            ago, drift = self.run.raw + self.bar.dev - then[1], min(drift + 1 / FPS, self.bar.err_since(then[2]) / FPS + self._stale())
        return max(0.0, ago), err + drift

    def since(self) -> dict[str, tuple[float, float]]:
        """Per note(): (battle seconds since, uncertainty). Better than the difference of two battle times."""
        return {} if self.lost else {k: self._ago(m) for k, m in self._done.items()}

    def seen(self) -> dict[str, tuple[float, float] | None]:
        """Per mark name: (battle seconds since the enemy appeared, uncertainty), None if that was missed."""
        out: dict[str, tuple[float, float] | None] = {}
        if self.marks is None:
            return out
        for name in self.marks.names:
            if name in self._sights and not self.run.lost:
                out[name] = self._ago(self._sights[name])
            elif name in self._sights or name in self.marks.missed or self.lost:
                out[name] = None
        return out


def watchable(state: Mapping[str, Any]) -> bool:
    """The spawn tiles look as learned: running, nothing selected (the camera tilts, the screen dims)."""
    return state.get("scene") == "battle_running" and state.get("speed") in ("1x", "2x")


# ----------------------------------------------------------------------------- learning


def appearances(samples: Sequence[tuple[float, float]], loud: float = LOUD) -> list[float]:
    """Times at which something appears on a tile, from (seconds, energy) of the watchable frames."""
    tile, out = _Tile(), []
    for t, e in samples:
        if tile.look(t, e, loud):
            out.append(t)
    return out


def common_marks(runs: Sequence[Sequence[float]], jump: float = 0.3) -> list[dict[str, Any]]:
    """Events of the first run; "use" when all the others have them too. The clocks may drift apart slowly."""
    first = list(runs[0])
    times = [[t] for t in first]
    for other in runs[1:]:
        off = 0.0
        for i, t in enumerate(first):
            best = min(other, key=lambda o: abs(o - t - off), default=None)
            if best is not None and abs(best - t - off) <= jump:
                times[i].append(best)
                off = best - t
    out = []
    for t, ts in zip(first, times):
        if len(ts) == len(runs) > 1:  # "err": the clocks of the recordings differ, so their mean is not exact either
            out.append({"t": round(float(np.mean(ts)), 3), "use": True, "err": round(2 * float(np.std(ts, ddof=1)) / len(ts) ** 0.5, 3)})
        else:
            out.append({"t": round(t, 3), "use": False})
    return out


def video_states(video: Path, profile: dict[str, Any] | None) -> Iterator[tuple[float, dict[str, Any], np.ndarray]]:
    from state_detect import detect_state

    rows = video.with_name(video.stem + ".frames.csv")
    if not rows.exists():
        raise SystemExit(f"{rows} is missing: record with ak_recorder.py (the real time of each frame is needed)")
    with rows.open(encoding="utf-8") as f:
        seconds = [float(r["elapsed_sec"]) for r in csv.DictReader(f)]
    cap = cv2.VideoCapture(str(video))
    try:
        for t in seconds:
            ok, bgr = cap.read()
            if not ok:
                break
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            yield t, detect_state(rgb, profile, fields={"speed"}), rgb
    finally:
        cap.release()


def from_battle_start(states: Iterator[tuple[float, dict[str, Any], np.ndarray]]) -> Iterator[tuple[float, dict[str, Any], np.ndarray]]:
    """Skip the loading screen: the battle starts when the speed icon is first readable."""
    begun = False
    for t, st, rgb in states:
        begun = begun or st.get("speed") is not None
        if begun:
            yield t, st, rgb


def scan(video: Path, boxes: Mapping[str, Sequence[int]], profile: dict[str, Any] | None,
         ref_size: Sequence[int]) -> dict[str, tuple[list[float], np.ndarray]]:
    """Per box: the clock and the picture of the tile in every watchable frame."""
    cv2.setNumThreads(2)
    clock = RunClock()
    times: list[float] = []
    patches: dict[str, list[np.ndarray]] = {k: [] for k in boxes}
    for t, st, rgb in from_battle_start(video_states(video, profile)):
        clock.update(t, game_rate(st))
        if clock.lost:
            break
        if watchable(st):
            times.append(clock.raw)
            for k, box in boxes.items():
                patches[k].append(tile_patch(rgb, box, ref_size))
    if not times:
        raise SystemExit(f"{video}: no battle found")
    return {k: (times, np.array(v)) for k, v in patches.items()}


def learn(videos: Sequence[Path], boxes: Mapping[str, Sequence[int]], profile: dict[str, Any] | None,
          ref_size: Sequence[int] = (1600, 900)) -> tuple[dict[str, Any], dict[str, np.ndarray]]:
    n = len(videos)
    with ProcessPoolExecutor(min(n, 4)) as pool:
        seen = list(pool.map(scan, videos, [boxes] * n, [profile] * n, [ref_size] * n))
    data: dict[str, Any] = {"ref_size": list(ref_size), "boxes": {}, "events": []}
    backgrounds = {}
    for k, box in boxes.items():
        bg = np.median(seen[0][k][1][::5], axis=0).astype(np.uint8)
        backgrounds[k] = bg
        data["boxes"][k] = {"box": list(box)}
        runs = [appearances([(t, float(np.abs(p.astype(np.int16) - bg).mean())) for t, p in zip(*s[k])]) for s in seen]
        data["events"] += [{"box": k, "name": f"{k}@{e['t']:.1f}", **e} for e in common_marks(runs)]
    data["events"].sort(key=lambda e: e["t"])
    return data, backgrounds


def load_marks(path: Path | str) -> SpawnMarks:
    p = Path(path)
    return SpawnMarks(json.loads(p.read_text(encoding="utf-8")), p.parent)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("learn", help="make a marks file from recordings")
    a.add_argument("--video", action="append", required=True, type=Path)
    a.add_argument("--box", action="append", required=True, help="name:x0,y0,x1,y1 in 1600x900 pixels, nothing selected")
    a.add_argument("--out", required=True, type=Path)
    a = sub.add_parser("replay", help="run the clock over a recording and list the corrections")
    a.add_argument("--video", required=True, type=Path)
    a.add_argument("--marks", required=True, type=Path)
    args = ap.parse_args()

    from ak_window import load_profile

    profile = load_profile(args.profile) if args.profile else None
    if args.cmd == "learn":
        boxes = {}
        for b in args.box:
            name, _, nums = b.partition(":")
            box = [int(n) for n in nums.split(",")]
            if len(box) != 4 or box[0] >= box[2] or box[1] >= box[3]:
                ap.error(f"bad --box {b}")
            boxes[name] = box
        data, backgrounds = learn(args.video, boxes, profile)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        for k, bg in backgrounds.items():
            file = f"{args.out.stem}_{k}.png"
            ok, png = cv2.imencode(".png", bg)
            (args.out.parent / file).write_bytes(png.tobytes())
            data["boxes"][k]["background"] = file
        args.out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(json.dumps({"out": str(args.out), "marks": sum(e["use"] for e in data["events"]), "events": len(data["events"])}))
        return
    clock = BattleClock(marks=load_marks(args.marks))
    for t, st, rgb in from_battle_start(video_states(args.video, profile)):
        clock.update(t, st, clock.marks.energies(rgb) if watchable(st) else None)  # type: ignore[union-attr]
        if clock.lost:
            break
    time, err = clock.read()
    print(json.dumps({"time": time and round(time, 2), "err": round(err, 3), "stopped": clock.reason, "fixes": clock.fixes},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
