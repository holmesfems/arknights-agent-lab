"""Overlay chart/1 tile centers on two saved battle screenshots. No game connection."""
from __future__ import annotations

import argparse
import sys
import json
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

from chart import load_chart
from chart_board import VIEWS, resolve_board
from chart_ops import OpFailed


def overlay(board, tiles, view, path):
    with Image.open(path) as src:
        board.check_aspect(src.width, src.height)
        image = src.convert("RGB")
    draw = ImageDraw.Draw(image)
    for tile in tiles:
        rx, ry = board.locate(tile, view)
        x = min(image.width - 1, round(rx * image.width))
        y = min(image.height - 1, round(ry * image.height))
        for width, color in [(5, "black"), (3, "cyan")]:
            draw.line((x - 9, y, x + 9, y), fill=color, width=width)
            draw.line((x, y - 9, x, y + 9), fill=color, width=width)
        label = f"{tile[0]},{tile[1]}"
        left = max(2, min(x + 10, image.width - draw.textlength(label) - 3))
        draw.text((left, y - 19 if y >= 20 else y + 6), label, fill="white",
                  stroke_width=2, stroke_fill="black")
    return image


def preview(board, chart, normal, tilted, out, stage=None):
    plan = load_chart(json.loads(chart.read_text(encoding="utf-8-sig")))
    camera = resolve_board(plan, board, stage)
    tiles = sorted({tuple(s["pos"]) for s in plan.steps if "pos" in s})
    if not tiles:
        raise ValueError("chart has no tile positions")
    images = {}
    for view, path in zip(VIEWS, (normal, tilted)):
        dest = out / f"{view}.png"
        if dest.exists():
            raise FileExistsError(f"{dest} already exists; choose a fresh output folder")
        images[dest] = overlay(camera, tiles, view, path)
    out.mkdir(parents=True, exist_ok=True)
    for dest, image in images.items():
        with dest.open("xb") as stream:
            image.save(stream, format="PNG")
        print(dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", type=Path, help="Explicit calibration instead of lookup by stage")
    parser.add_argument("--stage", help="Stage name if absent in the chart")
    for key in ("chart", "normal", "tilted", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    try:
        preview(**vars(args))
    except (OSError, ValueError, KeyError, TypeError, OpFailed, cv2.error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
