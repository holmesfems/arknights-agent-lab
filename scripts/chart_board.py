"""Resolve chart/1 tiles for both camera views without opening a device.

An explicit --board may be a legacy calibration without a stage name. Otherwise
select exactly one *.board.json by its stage field, never by a guessed filename.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

import cv2
import numpy as np

from chart import Chart
from chart_ops import OpFailed

BOARD_DIR = Path(__file__).resolve().parents[1] / "knowledge" / "stages" / "boards"
VIEWS = ("normal", "tilted")
UNIT_RECOVERY = {"ウルピスフォリア": 1.1}  # talent, from the game data; 1.15 with module Y stage 3


class Board:
    def __init__(self, data: Mapping[str, Any]) -> None:
        self.stage = data.get("stage")
        if "stage" in data and (not isinstance(self.stage, str) or not self.stage.strip()):
            raise ValueError("board stage must be a non-empty name")
        self.ref_w, self.ref_h = data["ref_size"]
        size = (self.ref_w, self.ref_h)
        if not all(type(n) is int and n > 0 for n in size):
            raise ValueError("ref_size must be [width, height] in pixels")
        self.names: dict[str, str] = dict(data.get("names", {}))
        self.tokens = set(data.get("tokens", []))
        self.recovery = float(data.get("recovery", 1.0))
        self.unit_recovery: dict[str, float] = {**UNIT_RECOVERY, **data.get("unit_recovery", {})}
        if self.recovery <= 0 or min(self.unit_recovery.values()) <= 0:
            raise ValueError("board: recovery must be positive")
        self._h: dict[str, np.ndarray] = {}
        self._exact: dict[str, dict[tuple[int, int], tuple[float, float]]] = {}
        for view in VIEWS:
            v = data["views"][view]
            if not isinstance(v, dict) or not isinstance(v.get("exact", {}), dict):
                raise ValueError(f"{view}: expected a view with an optional exact mapping")
            self._exact[view] = {}
            for key, point in v.get("exact", {}).items():
                tile = tuple(int(n) for n in key.split(","))
                if (len(tile) != 2 or min(tile) < 0 or tile in self._exact[view]
                        or not isinstance(point, (tuple, list)) or len(point) != 2
                        or not all(type(n) in (int, float) and 0 <= n < limit for n, limit in zip(point, size))):
                    raise ValueError(f"{view}: invalid exact tile {key!r} or pixel outside ref_size")
                self._exact[view][tile] = tuple(point)
            # With only a few measured tiles, refuse to extrapolate to any other tile.
            if data.get("calibrated") is False or v.get("calibrated") is False:
                raise ValueError(f"{view}: board is not calibrated")
            if "tiles" not in v and "px" not in v and self._exact[view]:
                continue
            tiles, px = np.array(v.get("tiles"), np.float64), np.array(v.get("px"), np.float64)
            if (px.ndim != 2 or px.shape[1] != 2 or len(px) < 4
                    or not ((px >= 0) & (px < size)).all()
                    or len(np.unique(px, axis=0)) != len(px)
                    or np.linalg.matrix_rank(px - px[0]) < 2):
                raise ValueError(f"{view}: fill px with at least four non-collinear points inside ref_size")
            if (tiles.shape != px.shape or not np.isfinite(tiles).all() or (tiles < 0).any()
                    or len(np.unique(tiles, axis=0)) != len(tiles)):
                raise ValueError(f"{view}: give a unique tile for each point")
            h, _ = cv2.findHomography(tiles, px)
            if h is None or not np.isfinite(h).all() or np.linalg.matrix_rank(h) < 3:
                raise ValueError(f"board view {view}: the tiles must not lie on one line")
            self._h[view] = h

    def check_aspect(self, width: int, height: int) -> None:
        if width <= 0 or height <= 0 or width * self.ref_h != height * self.ref_w:
            raise ValueError(f"{width}x{height}: aspect ratio differs from board ref_size {self.ref_w}x{self.ref_h}")

    def locate(self, pos: Any, view: str) -> tuple[float, float]:
        """Tile -> position relative to the frame (0..1), the same at any resolution."""
        c, r = pos
        if (c, r) in self._exact[view]:
            x, y = self._exact[view][(c, r)]
        elif view in self._h:
            x, y, w = self._h[view] @ np.array([c, r, 1.0])
            if w == 0:
                raise OpFailed(f"tile {list(pos)} cannot be projected in the {view} view")
            x, y = x / w, y / w
        else:
            raise OpFailed(f"tile {list(pos)} is not calibrated in the {view} view")
        rx, ry = float(x) / self.ref_w, float(y) / self.ref_h
        if not (0 <= rx < 1 and 0 <= ry < 1):
            raise OpFailed(f"tile {list(pos)} is off the screen in the {view} view")
        return rx, ry


def _read(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a board object")
    return data


def resolve_board(chart: Chart, path: Path | None = None, stage: str | None = None,
                  *, directory: Path = BOARD_DIR) -> Board:
    """Select the calibration. The chart, optional --stage and named board must agree."""
    if stage is not None and chart.stage is not None and stage != chart.stage:
        raise ValueError(f"--stage {stage!r} conflicts with chart stage {chart.stage!r}")
    name = chart.stage if stage is None else stage
    if name is not None and (not isinstance(name, str) or not name.strip()):
        raise ValueError("stage must be a non-empty name")
    if path is None:
        if not name:
            raise ValueError("give a chart stage, --stage or --board")
        matches = []
        for candidate in sorted(directory.glob("*.board.json")):
            data = _read(candidate)
            if data.get("stage") == name:
                matches.append((candidate, data))
        if not matches:
            raise ValueError(f"no board for {name!r} in {directory}; specify --board")
        if len(matches) > 1:
            raise ValueError(f"multiple boards for {name!r}: {[p.name for p, _ in matches]}; specify --board")
        path, data = matches[0]
    else:
        data = _read(path)
        if name and "stage" in data and data["stage"] != name:
            raise ValueError(f"{path}: board stage {data['stage']!r} conflicts with {name!r}")
    board = Board(data)
    board.stage = name or board.stage
    return board


def plan_tiles(chart: Chart, board: Board) -> dict[str, Any]:
    """Preflight all branches. A skill without pos follows the successful deploy at runtime."""
    tiles = {}
    for step in chart.steps:
        if "pos" not in step:
            continue
        col, row = step["pos"]
        key = f"{col},{row}"
        if key in tiles:
            continue
        tiles[key] = {}
        for view in VIEWS:
            try:
                x, y = board.locate(step["pos"], view)
            except OpFailed as exc:
                raise OpFailed(f"{step['id']}: {exc}") from exc
            tiles[key][view] = [round(x * board.ref_w), round(y * board.ref_h)]
    return {"stage": board.stage, "ref_size": [board.ref_w, board.ref_h], "tiles": tiles}
