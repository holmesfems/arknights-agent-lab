"""Build the CC 920 hand templates from saved battle screenshots, without game input."""
from __future__ import annotations

import argparse
import sys
import json
import os
from pathlib import Path
import re

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
DEST = HERE.parents[1] / "tmp" / "cc" / "hand_own"


def card_names():
    plan = json.loads((HERE / "results/plan920.json").read_text(encoding="utf-8"))
    return sorted({s["card"] for s in plan["steps"] if isinstance(s.get("card"), str)})


def screenshot(path):
    with Image.open(path) as image:
        if image.size != (1600, 900):
            raise ValueError(f"{path}: expected 1600x900, got {image.width}x{image.height}")
        return image.convert("RGB")


def extract(image, cards):
    # Validate the whole batch before writing. Variants such as mantra_b are
    # loaded alongside the base portrait by play.find_portrait.
    crops = {}
    names = card_names()
    for spec in cards:
        match = re.fullmatch(r"([a-z0-9]+)(?:_[a-z0-9]+)?=([0-9]+)", spec)
        if not match or match[1] not in names:
            raise ValueError(f"expected CARD=X or CARD_variant=X (see list): {spec}")
        x = int(match[2])
        if not 32 <= x <= image.width - 32:
            raise ValueError(f"capture would be outside the frame: {spec}")
        path = DEST / (spec.split("=")[0] + ".png")
        if path in crops or path.exists():
            raise ValueError(f"{path} already exists or was repeated; choose a new variant")
        strip = image.crop((x - 32, 818, x + 32, 866))
        low, high = strip.convert("L").getextrema()
        if low == high:
            raise ValueError(f"blank template: {spec}")
        crops[path] = strip

    DEST.mkdir(parents=True, exist_ok=True)
    for path, strip in crops.items():
        with path.open("xb") as output:
            strip.save(output, format="PNG")
        print(path)


def check(image, cards):
    # Import only for checks: play imports Windows APIs, but opens no backend
    # until a Runner is created. Use its exact threshold and variant handling.
    if os.name != "nt":
        raise ValueError("check uses play.py and requires Windows")
    from play import find_portrait

    frame = np.asarray(image)
    missing = False
    for name in cards:
        x, score = find_portrait(frame, name)
        print(f"{name}: x={x} score={score}")
        if x is None:
            missing = True
    return int(missing)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="show plan920 card names and local PNG files")
    create = sub.add_parser("extract", help="crop 64x48 portraits at the specified card centers")
    create.add_argument("screenshot", type=Path)
    create.add_argument("cards", nargs="+", metavar="CARD=X")
    verify = sub.add_parser("check", help="locate visible cards in another screenshot (Windows)")
    verify.add_argument("screenshot", type=Path)
    verify.add_argument("cards", nargs="+", choices=card_names(), metavar="CARD")
    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            for name in card_names():
                paths = [DEST / f"{name}.png", *sorted(DEST.glob(f"{name}_*.png"))]
                files = ", ".join(p.name for p in paths if p.is_file())
                print(f"{name}: {files or 'missing'}")
        elif args.command == "extract":
            extract(screenshot(args.screenshot), args.cards)
        else:
            return check(screenshot(args.screenshot), args.cards)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
