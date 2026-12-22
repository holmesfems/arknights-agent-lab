"""Turn a battle screenshot into numbers (JSON) so the agent does not have to look at it.

Reads, without OCR and in a few milliseconds per frame:
  scene        battle_running / battle_paused / other / black (from the pause button: ▶ = paused, ‖ = running)
  speed        1x / 2x / slow (slow = a deploy card is selected)
  cost         the cost number (white digits next to the cost bar)
  cost_phase   0-29 ticks inside the current cost point (from the cost bar; see cost_bar.py)
  enemies      [killed, total]  (top centre "12/65")
  life         remaining life points (the red number next to the tower icon)
  deploy_left  "剩余可放置角色: N"
  cards        deploy cards in the bottom strip: [{"x": cost icon px, "ready": bool}] (left to right);
               with --roster also "name", "score", "margin", "sure" (squad_roster.py)

Digits are matched against small glyph templates (templates/<profile>/hud/digits) after the
frame is scaled to the reference size (1600x900). Coordinates live in the profile's "hud"
section; the defaults below are the MuMu CN 1600x900 client (checked 2026-12-08).

Usage:
  python scripts/state_detect.py tmp/battle/m10.png [more.png ...]
  python scripts/state_detect.py --profile knowledge/profiles/mumu-cn.json live
  python scripts/state_detect.py --roster tmp/roster/roster.json live   # + who is on each card
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
DEFAULT_TEMPLATE_DIR = SCRIPTS_DIR / "templates" / "mumu-cn-1600x900" / "hud"

# Pixel boxes [x0, y0, x1, y1] in the reference frame size.
DEFAULT_HUD: dict[str, Any] = {
    "ref_size": [1600, 900],
    "template_dir": None,  # None -> DEFAULT_TEMPLATE_DIR; relative paths are resolved from the repo root
    "boxes": {
        "pause_btn": [1478, 28, 1548, 98],
        "speed_btn": [1340, 25, 1435, 100],
        "cost_digits": [1495, 612, 1600, 672],
        "enemy_digits": [640, 14, 800, 52],
        "life_digits": [900, 10, 990, 56],
        "deploy_left_digits": [1545, 688, 1600, 718],
        "card_icon_band": [0, 730, 1600, 762],
        "card_digit_rows": [755, 777],
    },
    "button_min_score": 0.8,
    "glyph_max_dist": 0.2,
}

GLYPH_SIZE = (16, 24)  # w, h of normalized glyphs


@dataclass
class Glyph:
    x: int  # left edge in the frame
    w: int
    h: int
    mask: np.ndarray


@dataclass
class Templates:
    glyphs: list[tuple[str, float, np.ndarray]] = field(default_factory=list)  # (char, aspect, 24x16 float)
    buttons: dict[str, np.ndarray] = field(default_factory=dict)  # name -> gray image


def repo_root() -> Path:
    return SCRIPTS_DIR.parent


def hud_config(profile: dict[str, Any] | None) -> dict[str, Any]:
    cfg = json.loads(json.dumps(DEFAULT_HUD))
    hud = (profile or {}).get("hud") or {}
    for k, v in hud.items():
        if k == "boxes":
            cfg["boxes"].update(v)
        elif not k.startswith("_"):
            cfg[k] = v
    return cfg


def _load_glyphs(d: Path) -> list[tuple[str, float, np.ndarray]]:
    index = json.loads((d / "index.json").read_text(encoding="utf-8"))
    out = []
    for g in index["glyphs"]:
        img = cv2.imdecode(np.fromfile(str(d / g["file"]), np.uint8), cv2.IMREAD_GRAYSCALE)
        out.append((g["char"], float(g["aspect"]), img.astype(np.float32) / 255.0))
    return out


@lru_cache(maxsize=8)
def load_templates(template_dir: str | None = None) -> Templates:
    tdir = Path(template_dir) if template_dir else DEFAULT_TEMPLATE_DIR
    if not tdir.is_absolute():
        tdir = repo_root() / tdir
    t = Templates()
    t.glyphs = _load_glyphs(tdir / "digits")
    for name in ("btn_play", "btn_pause", "spd_1x", "spd_2x", "spd_slow", "card_cost_icon"):
        p = tdir / f"{name}.png"
        if p.exists():
            img = cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)
            t.buttons[name] = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return t


# ----------------------------------------------------------------------------- glyphs


def text_mask(rgb: np.ndarray, color: str = "white") -> np.ndarray | None:
    """Bright text mask, relative to the brightest text in the crop (works on the dimmed pause screen)."""
    c = rgb[:, :, :3].astype(np.int16)
    if color == "red":
        r, g = c[:, :, 0], c[:, :, 1]
        score = r - g  # pink/red digits
        hi = np.percentile(score, 99.5)
        if hi < 40:
            return None
        return (score > hi * 0.55) & (r > 90)
    mn = c.min(axis=2)
    sat = c.max(axis=2) - mn
    hi = np.percentile(mn, 99.5)
    if hi < 90:
        return None
    return (mn > hi * 0.6) & (sat < 60)


def segment_glyphs(mask: np.ndarray, x_offset: int = 0, min_h: int = 8, min_area: int = 6) -> list[Glyph]:
    """Glyphs = connected components (specks dropped), merged when their columns overlap."""
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    comps = [
        (int(stats[i, 0]), int(stats[i, 0] + stats[i, 2]), i)
        for i in range(1, n)
        if stats[i, cv2.CC_STAT_AREA] >= min_area
    ]
    comps.sort()
    groups: list[list[tuple[int, int, int]]] = []
    for c in comps:
        if groups and c[0] < max(g[1] for g in groups[-1]):
            groups[-1].append(c)
        else:
            groups.append([c])
    out: list[Glyph] = []
    for grp in groups:
        x0, x1 = grp[0][0], max(g[1] for g in grp)
        gm = np.isin(labels[:, x0:x1], [g[2] for g in grp])
        rows = np.where(gm.any(axis=1))[0]
        h = int(rows[-1] - rows[0] + 1)
        if h < min_h:
            continue
        out.append(Glyph(x=x0 + x_offset, w=x1 - x0, h=h, mask=gm[rows[0] : rows[-1] + 1]))
    return out


def classify_glyph(
    g: Glyph, t: Templates, max_dist: float, glyphs: list[tuple[str, float, np.ndarray]] | None = None
) -> tuple[str | None, float]:
    asp = g.w / g.h
    if asp < 0.12:
        return "|", 0.0  # thin divider (the plain "1" is wider and has its own template)
    v = cv2.resize(g.mask.astype(np.float32), GLYPH_SIZE, interpolation=cv2.INTER_AREA)
    best: tuple[str | None, float] = (None, 9.9)
    for ch, t_asp, tv in glyphs if glyphs is not None else t.glyphs:
        d = float(np.abs(tv - v).mean()) + 0.5 * abs(t_asp - asp)
        if d < best[1]:
            best = (ch, d)
    if best[1] > max_dist:
        return None, best[1]
    return best


def read_digits(
    frame: np.ndarray, box: list[int], t: Templates, color: str = "white", min_h: int = 12, max_dist: float = 0.2,
    signed: bool = False,
) -> str | None:
    """Read a run of digits (and '/') in a box. None if nothing readable or any glyph is unknown.

    signed: also look for a minus sign, a flat glyph right before the first digit.
    """
    x0, y0, x1, y1 = box
    sub = frame[y0:y1, x0:x1]
    mask = text_mask(sub, color)
    if mask is None:
        return None
    found = segment_glyphs(mask, x_offset=x0, min_h=2 if signed else min_h)
    glyphs = [g for g in found if g.h >= min_h]
    chars: list[str] = []
    if signed and glyphs:
        first = glyphs[0]
        if any(g.h <= 0.2 * first.h and g.w >= 0.4 * first.h and 0 <= first.x - (g.x + g.w) <= 0.4 * first.h for g in found):
            chars.append("-")
    for g in glyphs:
        ch, _ = classify_glyph(g, t, max_dist)
        if ch is None:
            return None
        if ch == "|":
            continue
        chars.append(ch)
    s = "".join(chars)
    return s or None


def to_int(s: str | None) -> int | None:
    return int(s) if s and s.removeprefix("-").isdigit() else None


# ----------------------------------------------------------------------------- buttons


def match_button(frame_gray: np.ndarray, box: list[int], templates: dict[str, np.ndarray], names: list[str]) -> dict[str, float]:
    x0, y0, x1, y1 = box
    pad = 8
    h, w = frame_gray.shape
    area = frame_gray[max(0, y0 - pad) : min(h, y1 + pad), max(0, x0 - pad) : min(w, x1 + pad)]
    scores: dict[str, float] = {}
    for n in names:
        tpl = templates.get(n)
        if tpl is None or area.shape[0] < tpl.shape[0] or area.shape[1] < tpl.shape[1]:
            continue
        if float(area.std()) < 1.0:
            scores[n] = 0.0
            continue
        res = cv2.matchTemplate(area, tpl, cv2.TM_CCOEFF_NORMED)
        scores[n] = round(float(res.max()), 3)
    return scores


# ----------------------------------------------------------------------------- cards


def read_cards(frame: np.ndarray, gray: np.ndarray, hud: dict[str, Any], t: Templates) -> list[dict[str, Any]]:
    """Deploy cards in the bottom strip, found by the small cost icon above each card's cost.

    The cost digits under the icon are white (~255) when the card can be deployed now and grey
    (~128) when it cannot (not enough cost, or redeploying), so "ready" comes from their brightness.
    The cost itself is not read: it is fixed per operator and known from the squad.
    """
    tpl = t.buttons.get("card_cost_icon")
    if tpl is None:
        return []
    x0, y0, x1, y1 = hud["boxes"]["card_icon_band"]
    area = gray[y0:y1, x0:x1]
    res = cv2.matchTemplate(area, tpl, cv2.TM_CCOEFF_NORMED)
    th, tw = tpl.shape
    min_score = float(hud.get("card_icon_min_score", 0.58))
    cards: list[dict[str, Any]] = []
    scores = res.max(axis=0)
    order = np.argsort(-scores)
    taken: list[int] = []
    for xi in order:
        if scores[xi] < min_score:
            break
        if any(abs(int(xi) - o) < 60 for o in taken):
            continue
        taken.append(int(xi))
    dy0, dy1 = hud["boxes"]["card_digit_rows"]
    ready_min = float(hud.get("card_ready_min_level", 190))
    for xi in sorted(taken):
        cx = x0 + xi + tw // 2
        dig = frame[dy0:dy1, max(0, cx - 24) : cx + 24].astype(np.int16)
        mn = dig.min(axis=2)
        textish = mn[(mn > 100) & ((dig.max(axis=2) - mn) < 40)]
        level = float(np.percentile(textish, 90)) if textish.size >= 15 else 0.0
        cards.append({"x": int(cx), "ready": bool(level >= ready_min)})
    return cards


# ----------------------------------------------------------------------------- main entry


def to_ref(frame: np.ndarray, hud: dict[str, Any]) -> np.ndarray:
    rw, rh = hud["ref_size"]
    if frame.shape[1] != rw or frame.shape[0] != rh:
        frame = cv2.resize(frame, (rw, rh), interpolation=cv2.INTER_AREA)
    return frame[:, :, :3]


ALL_FIELDS = frozenset({"speed", "cost", "enemies", "life", "deploy_left", "cards"})


def detect_state(
    frame_rgb: np.ndarray,
    profile: dict[str, Any] | None = None,
    cost_bar: dict[str, Any] | None = None,
    with_cards: bool = True,
    fields: set[str] | frozenset[str] | None = None,
) -> dict[str, Any]:
    """Numbers for one RGB frame. Unknown values are None (never guessed).

    `fields` limits the work to some keys (the scene is always read); wait-until polls with it.
    """
    want = set(ALL_FIELDS if fields is None else fields)
    if not with_cards:
        want.discard("cards")
    hud = hud_config(profile)
    t = load_templates(hud.get("template_dir"))
    f = to_ref(frame_rgb, hud)
    gray = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
    boxes = hud["boxes"]
    md = float(hud["glyph_max_dist"])

    out: dict[str, Any] = {"scene": "other"}
    if float(gray[::8, ::8].mean()) < 12:
        out["scene"] = "black"
        return out

    btn = match_button(gray, boxes["pause_btn"], t.buttons, ["btn_play", "btn_pause"])
    best_btn = max(btn, key=btn.get) if btn else None
    if best_btn is None or btn[best_btn] < hud["button_min_score"]:
        return out

    out["scene"] = "battle_paused" if best_btn == "btn_play" else "battle_running"
    if "speed" in want or "cards" in want:
        spd = match_button(gray, boxes["speed_btn"], t.buttons, ["spd_1x", "spd_2x", "spd_slow"])
        best_spd = max(spd, key=spd.get) if spd else None
        out["speed"] = (
            {"spd_1x": "1x", "spd_2x": "2x", "spd_slow": "slow"}[best_spd]
            if best_spd and spd[best_spd] >= hud["button_min_score"]
            else None
        )
    if "cost" in want:
        out["cost"] = to_int(read_digits(f, boxes["cost_digits"], t, min_h=24, max_dist=md, signed=True))
        if cost_bar is not None:
            out["cost_phase"] = cost_bar.get("phase_est")
    if "enemies" in want:
        en = read_digits(f, boxes["enemy_digits"], t, min_h=12, max_dist=md)
        if en and en.count("/") == 1 and all(p.isdigit() for p in en.split("/")):
            a, b = en.split("/")
            out["enemies"] = [int(a), int(b)]
        else:
            out["enemies"] = None
    if "life" in want:
        out["life"] = to_int(read_digits(f, boxes["life_digits"], t, color="red", min_h=12, max_dist=md))
    if "deploy_left" in want:
        out["deploy_left"] = to_int(read_digits(f, boxes["deploy_left_digits"], t, min_h=10, max_dist=md))
    if "cards" in want:
        cards = read_cards(f, gray, hud, t)
        if out.get("speed") == "slow":
            # A card is selected: the strip is dimmed and the selected card is raised, so the
            # brightness of the digits says nothing about readiness.
            for c in cards:
                c["ready"] = None
        out["cards"] = cards
    return out


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # card names are Chinese; the Windows console default is cp932
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", help="Profile JSON (hud section, and backend for 'live')")
    ap.add_argument("--no-cards", action="store_true")
    ap.add_argument("--roster", help="roster.json from squad_roster.py read: add each card's name")
    ap.add_argument("images", nargs="+", help="Image paths, or 'live' to capture the game now")
    args = ap.parse_args()

    prof: dict[str, Any] = {}
    if args.profile:
        prof = json.loads(Path(args.profile).read_text(encoding="utf-8-sig"))

    results: dict[str, Any] = {}
    roster = None
    if args.roster and not args.no_cards:
        from squad_roster import Roster, name_cards

        roster = Roster.load(args.roster)

    def with_names(state: dict[str, Any], rgb: np.ndarray) -> dict[str, Any]:
        if roster is not None and state.get("cards"):
            state["cards"] = name_cards(rgb, state["cards"], roster)
        return state

    if args.images == ["live"]:
        from ak_window import load_profile
        from step_ctrl import read_bar, resolve_config
        from ak_backend import open_backend

        cfg = resolve_config(argparse.Namespace(profile=args.profile))
        with open_backend(cfg) as be:
            arr = be.capture_full()
        bar = read_bar(arr, cfg)
        results["live"] = with_names(detect_state(arr, prof, cost_bar=bar, with_cards=not args.no_cards), arr)
    else:
        for p in args.images:
            bgr = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR)
            if bgr is None:
                results[p] = {"error": "cannot read image"}
                continue
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            results[p] = with_names(detect_state(rgb, prof, with_cards=not args.no_cards), rgb)
    print(json.dumps(results if len(results) > 1 else next(iter(results.values())), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(main())
