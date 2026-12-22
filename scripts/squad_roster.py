"""Who is on the deploy cards: read the squad screen once, then match the battle's deploy cards to it.

MuMu CN 1600x900. The squad screen (编队, and the one after 开始行动 with 助战 and 开始行动) shows each
operator's name and the same portrait art that the deploy cards use, so the roster read there is
all a battle needs: a deploy card is matched only against the dozen squad cards, not every operator.

  python scripts/squad_roster.py read [--image squad.png] [--out tmp/roster]   # squad screen -> roster.json + art
  python scripts/squad_roster.py read --names names.json [--image squad.png]  # pre-battle slots, no OCR
  python scripts/squad_roster.py cards --roster tmp/roster/roster.json [--image battle.png]  # deploy cards -> names

A deploy card is the top ~57% of the portrait at about 0.78x and a squad card shows it about
1.02-1.12x larger, so the deploy card's clean middle band (below the class icon and cost, above
the elite mark) is found inside the squad art by template matching over a few scales.
"""
from __future__ import annotations

import argparse
import difflib
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from base_queue import PREFIXES, clean, load_class_table, strip_prefix, with_prefix  # noqa: E402
from daily_farm import REF_H, REF_W, Ocr, WinOcr  # noqa: E402

# ----------------------------------------------------------------------------- squad screen

# Rows of the dark mark at the bottom-left of each card (left of the elite chevron); its left
# end is the card's left edge. Columns are 193.5 px apart, but the screen scrolls sideways.
SQUAD_PROBE_Y = (345, 706)
SQUAD_ROW_TOP = (98, 459)  # top of the card frame (star row)
SQUAD_CARD_W = 155
SQUAD_NAME_ROWS = ((405, 440), (766, 801))
# Art without the star row / class icon (top) and the elite chevron (bottom).
SQUAD_ART_ROWS = (35, 165)  # relative to SQUAD_ROW_TOP
SQUAD_MARK_RUN = (35, 70)  # width of the dark mark run that starts a card
NAME_MIN_SIMILARITY = 0.5  # below this the slot is left out (empty support slot: 助战干员)


@dataclass
class SquadCard:
    row: int
    left: int
    y_offset: int = 0

    @property
    def art_box(self) -> tuple[int, int, int, int]:
        top = SQUAD_ROW_TOP[self.row] + self.y_offset
        return (max(0, self.left - 2), top + SQUAD_ART_ROWS[0], self.left + SQUAD_CARD_W + 5, top + SQUAD_ART_ROWS[1])


def find_squad_cards(bgr: np.ndarray, y_offset: int = 0) -> list[SquadCard]:
    """Cards on the squad screen, top row then bottom row, left to right."""
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.int32)
    cards: list[SquadCard] = []
    for row, y in enumerate(SQUAD_PROBE_Y):
        y += y_offset
        dark = gray[y - 2:y + 3].mean(0) < 70
        xs = np.where(dark)[0]
        if not len(xs):
            continue
        for run in np.split(xs, np.where(np.diff(xs) > 3)[0] + 1):
            if SQUAD_MARK_RUN[0] <= len(run) <= SQUAD_MARK_RUN[1] and run[0] + SQUAD_CARD_W <= bgr.shape[1]:
                cards.append(SquadCard(row, int(run[0]), y_offset))
    return cards


def name_images(bgr: np.ndarray, card: SquadCard) -> list[np.ndarray]:
    """OCR inputs for a card's name (white on dark, right-aligned): tight dark-on-white, and with a prefix word."""
    y0, y1 = (y + card.y_offset for y in SQUAD_NAME_ROWS[card.row])
    # Long names start left of the art, so take the whole bar; keep only white (not the yellow arrows).
    crop = bgr[y0:y1, card.left + 3:card.left + SQUAD_CARD_W - 2].astype(np.int32)
    g = crop.mean(2).astype(np.uint8)
    white = (crop.min(2) > 170) & (crop.max(2) - crop.min(2) < 40)
    ys, xs = np.where(white)
    if len(xs) < 15:
        return []
    t = 255 - g[max(0, ys.min() - 3):ys.max() + 4, max(0, xs.min() - 3):xs.max() + 4]
    tight = cv2.copyMakeBorder(cv2.resize(t, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC), 25, 25, 40, 40,
                               cv2.BORDER_CONSTANT, value=255)
    return [tight] + [with_prefix(t, v) for v in PREFIXES]


def snap_name(reads: Sequence[str], pool: Sequence[str]) -> tuple[str | None, float]:
    """The operator name for a card's OCR reads: (name, coverage).

    Windows OCR drops characters (often the first ones) and adds junk marks, but rarely
    invents real characters. So each name scores the characters it shares with every read,
    as one unbroken run, summed over the reads: a full read of 新约能天使 outweighs reads that
    lost the first characters and also fit 能天使, and 潮凛冬 still points to 怒潮凛冬, not 凛冬.
    Ties go to the shorter name. Coverage is the best single read's run over the name's length.
    """
    reads = [clean(r) for r in reads if clean(r)]
    if not reads:
        return None, 0.0
    best, best_key, best_cov = None, (0, 0), 0.0
    for name in pool:
        n = clean(name)
        if not n:
            continue
        runs = [difflib.SequenceMatcher(None, r, n, autojunk=False).find_longest_match(0, len(r), 0, len(n)).size
                for r in reads]
        key = (sum(runs), -len(n))
        if max(runs) >= min(2, len(n)) and key > best_key:
            best, best_key, best_cov = name, key, max(runs) / len(n)
    return best, best_cov


def read_names(bgr: np.ndarray, cards: Sequence[SquadCard], ocr: Ocr, pool: Sequence[str]) -> list[dict[str, Any]]:
    """Each card's name, from several OCR variants snapped to `pool` together."""
    batches = [name_images(bgr, c) for c in cards]
    flat = [im for b in batches for im in b]
    texts = ocr.read(flat) if flat else []
    out, i = [], 0
    for b in batches:
        reads = [strip_prefix(t) if k else clean(t) for k, t in enumerate(texts[i:i + len(b)])]
        i += len(b)
        name, score = snap_name(reads, pool)
        out.append({"name": name if score >= NAME_MIN_SIMILARITY else None, "similarity": round(score, 2), "reads": reads})
    return out


def build_roster(bgr: np.ndarray, ocr: Ocr, pool: Sequence[str]) -> list[dict[str, Any]]:
    cards = find_squad_cards(bgr)
    names = read_names(bgr, cards, ocr, pool)
    roster = []
    for slot, (card, nm) in enumerate(zip(cards, names)):
        if not nm["name"]:
            continue  # empty support slot, or a name that could not be read
        roster.append({"slot": slot, "row": card.row, "left": card.left, "name": nm["name"],
                       "similarity": nm["similarity"], "reads": nm["reads"],
                       "art_box": list(card.art_box)})
    return roster


def load_names(path: Path) -> dict[int, str]:
    """Zero-based pre-battle slots. Omit empty slots, including an unused support."""
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate slot {key}")
            result[key] = value
        return result

    raw = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    if not isinstance(raw, dict) or not raw:
        raise ValueError('expected a JSON object, e.g. {"0":"イネス","6":"マントラ"}')
    names = {}
    for slot, name in raw.items():
        if slot not in {str(i) for i in range(13)} or not isinstance(name, str) or not name.strip():
            raise ValueError(f"invalid slot {slot!r}: use 0..12 and non-empty names, omit empty slots")
        names[int(slot)] = name.strip()
    return names


def manual_roster(bgr: np.ndarray, names: dict[int, str]) -> list[dict[str, Any]]:
    """Only the pre-battle layout. Anchor each slot by position so an empty slot cannot shift later names."""
    candidates = []
    for offset in (0, 29):  # the CC screen without squad tabs sits 29 px lower at 1600x900
        found = {}
        for card in find_squad_cards(bgr, offset):
            column = round((card.left - 131) / 193.5)
            if 0 <= column <= 6 - card.row and abs(card.left - (131 + column * 193.5)) <= 10:
                found[7 * card.row + column] = card
        if names.keys() <= found.keys():
            candidates.append(found)
    if len(candidates) != 1:
        raise ValueError("cannot locate all named slots unambiguously on the pre-battle screen. "
                         "Check the image and slot numbers (top 0..5, support 6, bottom 7..12)")
    cards = candidates[0]
    return [{"slot": slot, "row": cards[slot].row, "left": cards[slot].left, "name": name,
             "similarity": None, "reads": [], "art_box": list(cards[slot].art_box)}
            for slot, name in sorted(names.items())]


# ----------------------------------------------------------------------------- deploy cards

DEPLOY_CARD_W = 133
DEPLOY_ICON_DX = 85  # state_detect's card x is the cost icon, this far right of the card's left edge
DEPLOY_CARD_ROWS = (740, 900)
# Rows of a deploy card that are compared: below the class icon and cost. The elite mark at the
# bottom-left is inside the lower rows; the taller band still separates look-alikes better.
DEPLOY_BAND = (40, 130)
MATCH_SCALES = tuple(np.round(np.arange(0.98, 1.17, 0.02), 2))  # squad art / deploy card, measured 1.02-1.12
MATCH_SHRINK = 2  # match at half size: ~25 ms a card; full size is 3x slower for little gain
SURE_MIN_SCORE = 0.6
SURE_MIN_MARGIN = 0.05


@dataclass
class Roster:
    """Squad cards to match against: (name, art at match size) per card."""

    arts: list[tuple[str, np.ndarray]]

    @classmethod
    def from_images(cls, named_arts: Sequence[tuple[str, np.ndarray]]) -> "Roster":
        return cls([(name, cv2.resize(art, None, fx=1 / MATCH_SHRINK, fy=1 / MATCH_SHRINK,
                                      interpolation=cv2.INTER_AREA).astype(np.float32)) for name, art in named_arts])

    @classmethod
    def load(cls, path: str | Path) -> "Roster":
        path = Path(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls.from_images([(c["name"], cv2.imdecode(np.fromfile(path.parent / c["art"], np.uint8),
                                                       cv2.IMREAD_COLOR)) for c in data["cards"]])


def deploy_band(bgr: np.ndarray, icon_x: int) -> np.ndarray:
    x0 = max(0, icon_x - DEPLOY_ICON_DX)
    y0 = DEPLOY_CARD_ROWS[0]
    return bgr[y0 + DEPLOY_BAND[0]:y0 + DEPLOY_BAND[1], x0:x0 + DEPLOY_CARD_W]


def match_score(band: np.ndarray, art: np.ndarray) -> float:
    """Best normalised correlation of a deploy-card band inside one squad art (at match size), over MATCH_SCALES.

    TM_CCOEFF_NORMED removes brightness and contrast, so a dimmed card (cost short, redeploying)
    matches like a bright one.
    """
    best = -1.0
    for s in MATCH_SCALES:
        t = cv2.resize(band, None, fx=s / MATCH_SHRINK, fy=s / MATCH_SHRINK, interpolation=cv2.INTER_AREA)
        if t.shape[0] > art.shape[0] or t.shape[1] > art.shape[1]:
            continue
        best = max(best, float(cv2.matchTemplate(art, t.astype(np.float32), cv2.TM_CCOEFF_NORMED).max()))
    return best


def identify_cards(bgr: np.ndarray, icon_xs: Sequence[int], roster: Roster) -> list[dict[str, Any]]:
    """Name of each deploy card (by state_detect's x): best squad card, its score, the gap to the next name, and
    whether that is clear enough to act on (`sure`)."""
    out = []
    for x in icon_xs:
        band = deploy_band(bgr, x)
        scores: dict[str, float] = {}
        for name, art in roster.arts:
            scores[name] = max(scores.get(name, -1.0), match_score(band, art))
        ranked = sorted(scores.items(), key=lambda kv: -kv[1])
        name, score = ranked[0] if ranked else (None, -1.0)
        margin = score - (ranked[1][1] if len(ranked) > 1 else -1.0)
        out.append({"x": int(x), "name": name, "score": round(score, 3), "margin": round(margin, 3),
                    "sure": bool(name and score >= SURE_MIN_SCORE and margin >= SURE_MIN_MARGIN)})
    return out


def name_cards(frame_rgb: np.ndarray, cards: Sequence[dict[str, Any]], roster: Roster) -> list[dict[str, Any]]:
    """state_detect's `cards` with `name`, `score`, `margin` and `sure` added."""
    bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
    if bgr.shape[:2] != (REF_H, REF_W):
        bgr = cv2.resize(bgr, (REF_W, REF_H), interpolation=cv2.INTER_AREA)
    named = identify_cards(bgr, [c["x"] for c in cards], roster)
    return [{**c, **{k: v for k, v in n.items() if k != "x"}} for c, n in zip(cards, named)]


# ----------------------------------------------------------------------------- CLI


def capture_rgb(profile: str | None) -> np.ndarray:
    from ak_backend import open_backend  # noqa: PLC0415  (only for live use)
    from step_ctrl import resolve_config  # noqa: PLC0415

    with open_backend(resolve_config(argparse.Namespace(profile=profile))) as be:
        return be.capture_full()


def load_image(path: str | None, profile: str | None) -> np.ndarray:
    """BGR at 1600x900, from a file or the game now."""
    if path:
        bgr = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
        if bgr is None:
            raise SystemExit(f"cannot read {path}")
    else:
        bgr = cv2.cvtColor(capture_rgb(profile), cv2.COLOR_RGB2BGR)
    if bgr.shape[:2] != (REF_H, REF_W):
        bgr = cv2.resize(bgr, (REF_W, REF_H), interpolation=cv2.INTER_AREA)
    return bgr


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", default="knowledge/profiles/mumu-cn.json", help="profile for capturing the game now")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("read", help="read the squad screen into a roster")
    r.add_argument("--image", help="a saved squad screen instead of the game now")
    r.add_argument("--names", type=Path, help="skip OCR with a JSON map of pre-battle slots to names "
                   "(top 0..5, support 6, bottom 7..12, left to right). Omit empty slots.")
    r.add_argument("--out", default="tmp/roster")
    c = sub.add_parser("cards", help="name the deploy cards of a battle screen")
    c.add_argument("--roster", default="tmp/roster/roster.json")
    c.add_argument("--image", help="a saved battle screen instead of the game now")
    args = ap.parse_args()

    try:
        names = load_names(args.names) if args.cmd == "read" and args.names else None
    except (OSError, ValueError) as exc:
        ap.error(f"--names: {exc}")
    bgr = load_image(args.image, args.profile)
    if args.cmd == "read":
        if names is None:
            roster = build_roster(bgr, WinOcr(lang="zh-Hans-CN"), list(load_class_table()))
        else:
            try:
                roster = manual_roster(bgr, names)
            except ValueError as exc:
                ap.error(f"--names: {exc}")
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        for c in roster:
            x0, y0, x1, y1 = c["art_box"]
            c["art"] = f"art_{c['slot']:02d}.png"
            cv2.imencode(".png", bgr[y0:y1, x0:x1])[1].tofile(out / c["art"])
        (out / "roster.json").write_text(json.dumps({"cards": roster}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({"roster": str(out / "roster.json"), "names": [c["name"] for c in roster]}, ensure_ascii=False))
    else:
        from state_detect import detect_state  # noqa: PLC0415

        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        cards = detect_state(rgb, None, fields={"cards"}).get("cards") or []
        print(json.dumps(name_cards(rgb, cards, Roster.load(args.roster)), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
