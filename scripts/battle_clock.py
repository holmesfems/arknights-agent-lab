"""Battle time without the cost bar as the master (cost recovery changes with contracts and operators).

  1. RunClock   counts how long the battle was really running, frame by frame: paused 0, 1x 1, 2x 2,
                card or unit selected 0.2. Works in every stage; drifts a few milliseconds per pause.
  2. SpawnMarks sets the clock right when an enemy appears on a known spawn tile at a known time.
  3. BarPhase   reads the frame within the second from the cost bar, only while the bar is seen to move at
                the normal 1 cost per second.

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


class BarPhase:
    """Frame within the second from the cost bar, and whether the bar can be believed."""

    WINDOW = 3.0
    VERIFY = 2.0
    TOLERANCE = 4.0  # frames the bar may gain or lose against the running time within WINDOW

    def __init__(self, px_per_tick: float, frame_exact: bool = False, px_err: float = 1.0) -> None:
        self.ppt = px_per_tick
        err = px_err / px_per_tick
        self.whole = frame_exact and err < 0.5
        self.err = 0.0 if self.whole else err + 0.5  # frames
        self.broken = False
        self._last: tuple[float, float] | None = None
        self._sum = 0.0
        self._log: deque[tuple[float, float]] = deque()
        self._first = 0.0

    def update(self, width: float | None, raw: float) -> float | None:
        """Phase in frames, or None while the bar is unreadable, unverified or not at normal speed."""
        if width is None or self.broken:
            return None
        phase = min(29.9, max(0.0, width / self.ppt))
        if self.whole:
            phase = min(29.0, float(round(phase)))
        if self._last is None:
            self._first = raw
        else:
            ran = (raw - self._last[1]) * FPS
            if ran > FPS:  # may have stood still at 99 meanwhile
                self.broken = True
                return None
            self._sum += (phase - self._last[0] - ran + FPS / 2) % FPS - FPS / 2
        self._last = phase, raw
        self._log.append((raw, self._sum))
        while len(self._log) > 1 and raw - self._log[1][0] >= self.WINDOW:
            self._log.popleft()
        sums = [s for _, s in self._log]
        if max(sums) - min(sums) > self.TOLERANCE + 2 * self.err:
            self.broken = True
            return None
        return phase if raw - self._first >= self.VERIFY else None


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
       "events": [{"box": "gate", "t": 14.2, "use": true, "err": 0.05}, ...]}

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
                img = cv2.imread(str(Path(folder) / v["background"]), cv2.IMREAD_GRAYSCALE)
                if img is None:
                    raise ValueError(f"marks: cannot read the background of {k}")
                self.background[k] = img
        self.tiles = {k: _Tile() for k in self.boxes}
        self._judged: set[int] = set()
        self.misses = 0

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
            if len(near) == 1 and self.events[near[0]].get("use", True):
                # Learned times are those of the first frame, at 30 fps, that shows the enemy.
                ev = self.events[near[0]]
                hit = (ev["t"] + max(0.0, gap / 2 - 0.5 / FPS), gap / 2 + 0.07 + ev.get("err", 0.0), near[0])
                self._judged.add(near[0])
                self.misses = 0
        for i, ev in enumerate(self.events):
            if i in self._judged or time < ev["t"] + err + 2 * MARK_SLACK:
                continue
            self._judged.add(i)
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
    bar: BarPhase | None = None
    marks: SpawnMarks | None = None
    run: RunClock = field(default_factory=RunClock)
    fixes: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._offset = self.start
        self._base = self.start_err
        self._stops0 = self._var0 = 0.0
        self.reason: str | None = None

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
            if self.marks.misses >= 2:
                self.reason = "two marked enemies in a row did not appear when expected"
                return
            if hit and hit[1] < self.err:
                self.fixes.append({"mark": self.marks.events[hit[2]]["t"], "moved": round(hit[0] - self.time, 3)})
                self._set(hit[0], hit[1])
        phase = self.bar.update(state.get("bar_width"), self.run.raw) if self.bar and rate is not None else None
        if phase is not None and self.err <= 0.5:
            assert self.bar is not None
            near = self.time * FPS
            total = near + (phase - near + FPS / 2) % FPS - FPS / 2
            if abs(total - near) > self.err * FPS + self.bar.err + 1:
                self.bar.broken = True
            else:
                self._set(max(0.0, total / FPS), self.bar.err / FPS)

    def read(self) -> tuple[float | None, float]:
        if self.lost or not self.run.started:
            return None, 0.0
        return self.time, self.err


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
        data["events"] += [{"box": k, **e} for e in common_marks(runs)]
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
