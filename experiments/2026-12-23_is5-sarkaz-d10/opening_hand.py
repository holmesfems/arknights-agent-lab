"""Identify cards from one manually checked opening hand. No device input.

Call locate on a fresh paused frame for each deployment. A past result is
invalid after deployment, retreat, skill use, or any other change of hand.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Sequence

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import squad_roster as sr  # noqa: E402
from chart_device import panel_state  # noqa: E402
from state_detect import detect_state  # noqa: E402


class ReviewNeeded(ValueError):
    """The card could not be confirmed. Leave the battle paused."""


def unique_ready(cards: Sequence[dict[str, Any]], name: str) -> int:
    """Return the current cost-icon x, in the same reference frame as the HUD."""
    candidates = [c for c in cards if c.get("name") == name and c.get("sure") is True]
    if len(candidates) != 1:
        raise ReviewNeeded(f"{name}: expected one confident match, got {len(candidates)}")
    card = candidates[0]
    if card.get("ready") is not True:
        raise ReviewNeeded(f"{name}: card not ready")
    return card["x"]


def paused_hand(rgb: np.ndarray, profile: dict) -> list[dict]:
    if rgb.shape != (sr.REF_H, sr.REF_W, 3) or rgb.dtype != np.uint8:
        raise ReviewNeeded("expected a full 1600x900 uint8 RGB capture")
    state = detect_state(rgb, profile)
    if (state.get("scene") != "battle_paused" or state.get("speed") not in {"1x", "2x"}
            or panel_state(rgb)["panel_open"]):
        raise ReviewNeeded("expected a paused battle with no selection")
    cards = state.get("cards") or []
    if not cards:
        raise ReviewNeeded("no deploy cards detected")
    xs = [c["x"] for c in cards]
    if any(b - a < sr.DEPLOY_CARD_W for a, b in zip(xs, xs[1:])):
        raise ReviewNeeded("overlapping cards or ambiguous positions")
    return cards


class OpeningHand:
    """Use the first in-battle hand as templates, in verified left-to-right order."""

    def __init__(self, rgb: np.ndarray, profile: dict, names: Sequence[str]):
        cards = paused_hand(rgb, profile)
        if isinstance(names, str) or len(names) != len(cards):
            raise ReviewNeeded("label every opening card, including devices")
        if (any(not isinstance(name, str) or not name or name != name.strip() for name in names)
                or len(set(names)) != len(names)):
            raise ReviewNeeded("expected unique nonempty labels")
        self.profile = profile
        arts = []
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        # Keep a narrow border for jitter in the HUD's cost icon.
        strip_y = sr.DEPLOY_CARD_ROWS[0]
        y0, y1 = (strip_y + y for y in sr.DEPLOY_BAND)
        for card, name in zip(cards, names):
            x = card["x"] - sr.DEPLOY_ICON_DX
            if x < 0 or x + sr.DEPLOY_CARD_W > sr.REF_W:
                raise ReviewNeeded("partial card at the edge")
            art = bgr[y0 - 8:y1 + 8, max(0, x - 7):x + sr.DEPLOY_CARD_W + 7]
            arts.append((name, art))
        self.roster = sr.Roster.from_images(arts)
        named = sr.name_cards(rgb, cards, self.roster)
        if [c["name"] for c in named if c["sure"]] != list(names):
            raise ReviewNeeded("opening portraits cannot be distinguished")

    def read(self, rgb: np.ndarray) -> list[dict]:
        return sr.name_cards(rgb, paused_hand(rgb, self.profile), self.roster)

    def locate(self, rgb: np.ndarray, name: str) -> int:
        return unique_ready(self.read(rgb), name)
