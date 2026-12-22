"""Which game frame is this? Reads it from the picture of an area of the paused screen.

Enemies walk and animate the same way in every battle, and their picture changes once per game frame. So a paused
screen can be compared with templates of the same moment, one per game frame. The templates come from a battle in
which the moment was passed in tiny steps (resume and pause at once with a unit or card selected, about 0.2 game
frame each). They only fit the same view: paused, with the same unit (or any card) selected, 1600x900.

1. write the step with "after_match": ["corner", 0] and "around": 23.5 in the chart (see chart.py)
2. record it, twice:  timeline.py --profile P.json play chart.json --board B --roster R --record-scene tmp/corner1
3. choose the area:   scene_match.py build --name corner --run tmp/corner1 --check tmp/corner2 --out scenes.json
   look at the sheet it writes and, if frame 0 is not the wanted one, build again with --zero N
4. play:              timeline.py ... play chart.json ... --scenes scenes.json

The area is found by itself (or give --box x0,y0,x1,y1). Around the moment it must change at every game frame, and the frames must
differ clearly more from each other than two looks at the same frame do; otherwise no scene is written.
A screen counts as recognised only when exactly one template is within its limit.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Iterable, Sequence

import cv2
import numpy as np

REF = (1600, 900)
SIZES = ((150, 100), (100, 100), (220, 140))  # areas tried, in pixels
STRIDE = 25
FIELD = (100, 110, 1500, 640)  # the map: no HUD, cost bar or hand
PAUSE_TEXT = (560, 370, 1040, 530)
MIN_RATIO = 2.5  # neighbouring frames differ at least this much more than two looks at one frame
MIN_SAME = 0.4  # grey levels; noise to allow for even when the recording showed less
MIN_FRAMES = 4


class SceneError(ValueError):
    pass


def grey(frame_rgb: np.ndarray) -> np.ndarray:
    if frame_rgb.shape[1::-1] != REF:
        frame_rgb = cv2.resize(frame_rgb, REF, interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(frame_rgb[:, :, :3], cv2.COLOR_RGB2GRAY)


def _crop(img: np.ndarray, box: Sequence[int]) -> np.ndarray:
    x0, y0, x1, y1 = box
    return img[..., y0:y1, x0:x1].astype(np.float32)


class Scene:
    def __init__(self, box: Sequence[int], first: int, limits: Sequence[float], templates: np.ndarray, select: dict[str, Any] | None = None) -> None:
        """`first`: game frame of templates[0], counted from the moment the scene stands for. `limits`: the
        largest difference to each template that still counts as that frame."""
        self.box, self.first, self.select = [int(v) for v in box], first, dict(select or {})
        self.limits = np.asarray(limits, np.float64)
        self.templates = templates.astype(np.float32)
        if self.limits.shape != (len(self.templates),):
            raise SceneError("a scene needs one limit per template")

    @property
    def last(self) -> int:
        return self.first + len(self.templates) - 1

    def match(self, img: np.ndarray) -> int | None:
        """Game frame relative to the scene's moment, or None when it is not clearly one of the templates."""
        score = np.abs(self.templates - _crop(img, self.box)).mean(axis=(1, 2))
        near = np.flatnonzero(score <= self.limits)
        return self.first + int(near[0]) if len(near) == 1 else None


class Scenes:
    def __init__(self, scenes: dict[str, Scene] | None = None) -> None:
        self.scenes = dict(scenes or {})

    @property
    def names(self) -> set[str]:
        return set(self.scenes)

    def match(self, name: str, frame_rgb: np.ndarray) -> int | None:
        return self.scenes[name].match(grey(frame_rgb))

    def span(self, name: str) -> tuple[int, int]:
        return self.scenes[name].first, self.scenes[name].last

    def select(self, name: str) -> dict[str, Any]:
        return self.scenes[name].select


def load_scenes(path: str | Path) -> Scenes:
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for name, s in data["scenes"].items():
        img = cv2.imdecode(np.frombuffer((path.parent / s["image"]).read_bytes(), np.uint8), cv2.IMREAD_GRAYSCALE)
        x0, y0, x1, y1 = s["box"]
        if img is None or img.shape[1] != x1 - x0 or img.shape[0] % (y1 - y0):
            raise SceneError(f"{name}: {s['image']} does not fit the box")
        out[name] = Scene(s["box"], s["first"], s["limits"], img.reshape(-1, y1 - y0, x1 - x0), s.get("select"))
    return Scenes(out)


def save_scene(path: str | Path, name: str, scene: Scene) -> None:
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"scenes": {}}
    image = f"{path.stem}_{name}.png"
    x0, _, x1, _ = scene.box
    ok, png = cv2.imencode(".png", np.rint(scene.templates).astype(np.uint8).reshape(-1, x1 - x0))
    path.parent.mkdir(parents=True, exist_ok=True)
    (path.parent / image).write_bytes(png.tobytes())
    data["scenes"][name] = {"box": scene.box, "first": scene.first, "limits": [round(float(v), 3) for v in scene.limits], "select": scene.select, "image": image}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# ----------------------------------------------------------------------------- recordings


def save_run(folder: str | Path, greys: Iterable[np.ndarray], meta: dict[str, Any]) -> None:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    np.save(folder / "frames.npy", np.stack(list(greys)))
    (folder / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


def load_run(folder: str | Path) -> tuple[np.ndarray, dict[str, Any]]:
    folder = Path(folder)
    return np.load(folder / "frames.npy"), json.loads((folder / "meta.json").read_text(encoding="utf-8"))


# ----------------------------------------------------------------------------- making templates


def split_frames(crops: np.ndarray, zero: int) -> list[list[np.ndarray]]:
    """Ways to split the pauses around pause `zero` into game frames. Only a stretch in which the picture changes at an
    even pace is used: an enemy that stands still, or a frame that looks like the one before, ends it."""
    d = np.abs(np.diff(crops, axis=0)).mean(axis=(1, 2))
    out: dict[tuple[int, int, int], list[np.ndarray]] = {}
    for limit in np.geomspace(2 * MIN_SAME, max(float(d.max()), 2 * MIN_SAME) * 0.99, 14):
        edges = np.concatenate([[0], np.flatnonzero(d > limit) + 1, [len(crops)]])
        size = np.diff(edges)
        k = int(np.searchsorted(edges, zero, side="right")) - 1
        usual = float(np.median(size[max(1, k - 3):k + 4] if len(size) > 5 else size))

        def even(i: int) -> bool:
            whole = 0 < i < len(size) - 1  # the first and the last frame may be cut off
            return size[i] <= 1.8 * usual + 1 and (not whole or size[i] >= 0.4 * usual)

        if usual < 2 or not even(k):
            continue
        lo = hi = k
        while lo > 0 and even(lo - 1):
            lo -= 1
        while hi < len(size) - 1 and even(hi + 1):
            hi += 1
        if hi - lo + 1 >= MIN_FRAMES:
            out[lo, hi, len(edges)] = [np.arange(edges[i], edges[i + 1]) for i in range(lo, hi + 1)]
    return list(out.values())


def measure(crops: np.ndarray, groups: list[np.ndarray], zero: int) -> tuple[list[np.ndarray], np.ndarray, np.ndarray, np.ndarray] | None:
    """(groups, templates, and per template: largest difference within its frame, smallest to any other pause).

    Frames at the ends that look like pauses outside the stretch are left out."""
    means = np.rint(np.stack([crops[g].mean(axis=0) for g in groups]))
    diff = np.stack([np.abs(crops - m).mean(axis=(1, 2)) for m in means])  # template x pause
    lo, hi = 0, len(groups)
    while hi - lo >= MIN_FRAMES and zero in range(groups[lo][0], groups[hi - 1][-1] + 1):
        same = np.array([max(float(diff[i, groups[i]].max()), MIN_SAME) for i in range(lo, hi)])
        other = np.array([np.delete(diff[i], groups[i]).min() for i in range(lo, hi)])
        worst = int(np.argmin(other / same))
        if other[worst] >= MIN_RATIO * same[worst]:
            return groups[lo:hi], means[lo:hi], same, other
        if worst < (hi - lo) / 2:
            lo += worst + 1
        else:
            hi = lo + worst
    return None


def check_run(scene: Scene, frames: np.ndarray) -> dict[str, Any]:
    """How the scene reads another battle's recording. `ok`: every pause between the first and the last recognised
    one is recognised, frame after frame in order."""
    got = [scene.match(f) for f in frames]
    hits = [i for i, g in enumerate(got) if g is not None]
    part = got[hits[0]:hits[-1] + 1] if hits else []
    steps = [b - a for a, b in zip(part, part[1:]) if a is not None and b is not None]
    distinct = len({g for g in part if g is not None})
    ok = distinct >= MIN_FRAMES and None not in part and all(s in (0, 1) for s in steps)
    return {"ok": ok, "recognised": len(hits), "pauses": len(part), "frames": distinct}


def _boxes(shape: tuple[int, int]) -> list[tuple[int, int, int, int]]:
    out = []
    for w, h in SIZES:
        for y in range(FIELD[1], min(FIELD[3], shape[0]) - h + 1, STRIDE):
            for x in range(FIELD[0], min(FIELD[2], shape[1]) - w + 1, STRIDE):
                if x + w <= PAUSE_TEXT[0] or x >= PAUSE_TEXT[2] or y + h <= PAUSE_TEXT[1] or y >= PAUSE_TEXT[3]:
                    out.append((x, y, x + w, y + h))
    return out


def _promising(frames: np.ndarray, boxes: list[tuple[int, int, int, int]], keep: int) -> list[tuple[int, int, int, int]]:
    """The boxes in which a few steps change the picture much more than most steps do."""
    b = np.array(boxes)
    area = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    d = np.empty((len(frames) - 1, len(b)))
    for i in range(len(frames) - 1):
        s = cv2.integral(cv2.absdiff(frames[i + 1], frames[i]))
        d[i] = (s[b[:, 3], b[:, 2]] - s[b[:, 1], b[:, 2]] - s[b[:, 3], b[:, 0]] + s[b[:, 1], b[:, 0]]) / area
    score = np.quantile(d, 0.93, axis=0) / np.maximum(np.quantile(d, 0.7, axis=0), MIN_SAME)
    return [boxes[i] for i in np.argsort(-score)[:keep]]


def build(frames: np.ndarray, meta: dict[str, Any], checks: Sequence[np.ndarray] = (), box: Sequence[int] | None = None,
          zero: int | None = None) -> tuple[Scene, dict[str, Any]]:
    """The scene with the clearest area. `zero`: the recorded pause that shows the moment; by default the first one
    whose battle time has reached `around`."""
    if zero is None:
        times, around = meta.get("times") or [], meta.get("around")
        reached = [i for i, t in enumerate(times) if t is not None and around is not None and t >= around - 1e-6]
        if not reached:
            raise SceneError("the recording does not reach `around`: say which pause is the moment (zero)")
        zero = reached[0]
    if not 0 <= zero < len(frames):
        raise SceneError(f"zero must be 0..{len(frames) - 1}")
    best: tuple[float, Scene, dict[str, Any]] | None = None
    failed_checks = 0
    near = frames[max(0, zero - 60):zero + 30]
    for b in [tuple(box)] if box else _promising(near, _boxes(frames.shape[1:]), 120):
        crops = _crop(frames, b)
        for split in split_frames(crops, zero):
            found = measure(crops, split, zero)
            if found is None:
                continue
            groups, templates, same, other = found
            before = next(i for i, g in enumerate(groups) if zero in g)
            # Long and clear; it needs frames before the moment to see it coming.
            score = min(float((other / same).min()), 5.0) * min(len(groups), 12) * min(before, 3)
            if score <= (best[0] if best else 0):
                continue
            scene = Scene(b, -before, np.sqrt(same * other), templates, meta.get("select"))
            results = [check_run(scene, c) for c in checks]
            if not all(r["ok"] for r in results):
                failed_checks += 1
                continue
            best = score, scene, {
                "box": list(b), "zero": zero, "first": scene.first, "last": scene.last, 
                "same": [round(float(v), 2) for v in same], "other": [round(float(v), 2) for v in other], "checks": results, "pauses": [int(g[0]) for g in groups]}
    if best is None:
        raise SceneError(f"{failed_checks} areas were clear but did not fit the other recording" if failed_checks
                         else f"no area shows every game frame clearly around pause {zero}")
    return best[1], best[2]


def sheet(frames: np.ndarray, report: dict[str, Any], margin: int = 60) -> np.ndarray:
    """One picture per game frame, labelled with its number, to choose the moment from."""
    x0, y0, x1, y1 = report["box"]
    x0, y0, x1, y1 = max(0, x0 - margin), max(0, y0 - margin), min(REF[0], x1 + margin), min(REF[1], y1 + margin)
    cells = []
    for i, p in enumerate(report["pauses"]):
        c = cv2.convertScaleAbs(frames[p][y0:y1, x0:x1], alpha=1.8)
        cv2.putText(c, f"zero={p} ({i + report['first']:+d}F)", (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, 255, 1, cv2.LINE_AA)
        cells.append(c)
    cols = 5
    cells += [np.zeros_like(cells[0])] * (-len(cells) % cols)
    return np.vstack([np.hstack(cells[i:i + cols]) for i in range(0, len(cells), cols)])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("build", help="make a scene from recordings")
    a.add_argument("--name", required=True)
    a.add_argument("--run", required=True, help="folder written by timeline.py play --record-scene")
    a.add_argument("--check", action="append", default=[], help="recording of the same moment in another battle")
    a.add_argument("--box", help="x0,y0,x1,y1 in 1600x900 pixels (default: found by itself)")
    a.add_argument("--zero", type=int, help="recorded pause that is the moment, as on the sheet (default: when `around` is reached)")
    a.add_argument("--out", required=True, help="scenes file; other scenes in it are kept")
    args = ap.parse_args()
    if not args.name.replace("-", "").replace("_", "").isalnum():
        ap.error("--name: letters, digits, - and _ only")
    frames, meta = load_run(args.run)
    box = [int(v) for v in args.box.split(",")] if args.box else None
    if box and not (len(box) == 4 and 0 <= box[0] < box[2] <= REF[0] and 0 <= box[1] < box[3] <= REF[1]):
        ap.error("bad --box")
    try:
        scene, report = build(frames, meta, [load_run(c)[0] for c in args.check], box, args.zero)
    except SceneError as e:
        raise SystemExit(f"no scene written: {e}")
    save_scene(args.out, args.name, scene)
    picture = Path(args.run) / f"{args.name}_sheet.png"
    ok, png = cv2.imencode(".png", sheet(frames, report))
    picture.write_bytes(png.tobytes())
    if not args.check:
        report["warning"] = "not checked against another battle (--check)"
    print(json.dumps({"out": args.out, "sheet": str(picture), **report}, ensure_ascii=False))


if __name__ == "__main__":
    main()
