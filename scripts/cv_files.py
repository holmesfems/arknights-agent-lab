"""OpenCV image codecs with Python filesystem paths (including Unicode on Windows)."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


def read_image(path: str | Path, flags: int = cv2.IMREAD_COLOR) -> np.ndarray | None:
    """Like imread, return None for missing, empty or undecodable inputs."""
    try:
        raw = Path(path).read_bytes()
    except OSError:
        return None
    if not raw:
        return None
    return cv2.imdecode(np.frombuffer(raw, np.uint8), flags)


def write_image(path: str | Path, image: np.ndarray, params: list[int] | None = None) -> None:
    """Write to an existing directory and report write failures to the caller."""
    dest = Path(path)
    ok, raw = cv2.imencode(dest.suffix, image, params or [])
    if not ok:
        raise OSError(f"could not encode {dest}")
    dest.write_bytes(raw.tobytes())
