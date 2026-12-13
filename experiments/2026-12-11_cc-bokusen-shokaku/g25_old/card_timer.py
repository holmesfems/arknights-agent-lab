"""Read the redeploy countdown on deploy cards (MuMu CN 1600x900), e.g. "32.7" -> 32.7.

The countdown is white text inside a ring under the card's cost. It is a game clock that
ignores pauses and slow motion, so plans can wait for "card timer <= T" instead of fixed ms.

    python card_timer.py read SHOT.png [SHOT.png ...]     # print every card's timer
    python card_timer.py build                            # rebuild glyphs from LABELS
    python card_timer.py check                            # read HOLDOUT shots and compare

Glyphs live in timer_digits/ next to this file (16x24 averages, same format as the HUD digits).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import state_detect as sd  # noqa: E402

GLYPH_DIR = HERE / "timer_digits"
ROW = (816, 845)          # y band of the countdown digits
DX = -18.5                  # ring centre relative to the card's cost icon x
CY = 830                  # ring centre y
R_IN = 32.5               # pixels this far from the ring centre are dropped (the ring itself)
HALF_W = 40               # half width of the box
DIGIT_H = (19, 26)        # digit glyph height; the dot and ring pieces fall outside

# Screenshots from Run 30 with the timers read by eye, by card index (left to right).
LABELS = {
    "tmp/cc/r30_549_full.png": {0: "32.7", 4: "48.7", 5: "77.6", 7: "47.9", 10: "92.7"},
    "tmp/cc/r30_644_full.png": {1: "76.6", 4: "0.3", 5: "29.2", 6: "68.4", 9: "78.4", 10: "44.3"},
    "tmp/cc/r30_689_full.png": {0: "91.3", 1: "46.3", 5: "38.1", 8: "48.0", 9: "14.0"},
    "tmp/cc/r30_583_full.png": {0: "5.3", 1: "97.6", 4: "21.3", 5: "50.2", 6: "89.4", 7: "20.5", 10: "65.3"},
}
HOLDOUT = {
    "tmp/cc/r30_608_full.png": {0: "0.3", 1: "92.6", 4: "16.2", 5: "45.2", 6: "84.4", 7: "15.4", 9: "94.3", 10: "60.3"},
    "tmp/cc/r30_672_full.png": {0: "62.8", 3: "15.5", 4: "54.6", 7: "64.6", 8: "30.5"},
}

_glyphs: list[tuple[str, float, np.ndarray]] | None = None


def _box(card_x: int) -> list[int]:
    c = round(card_x + DX)
    return [c - HALF_W, ROW[0], c + HALF_W, ROW[1]]


def digit_glyphs(frame: np.ndarray, card_x: int) -> list[sd.Glyph]:
    x0, y0, x1, y1 = _box(card_x)
    mask = sd.text_mask(frame[y0:y1, x0:x1, :3], "white")
    if mask is None:
        return []
    yy, xx = np.mgrid[y0:y1, x0:x1]
    mask = mask & (np.hypot(xx - (card_x + DX), yy - CY) < R_IN)
    gl = sd.segment_glyphs(mask, x_offset=x0, min_h=14)
    return [g for g in gl if DIGIT_H[0] <= g.h <= DIGIT_H[1]]


def load_glyphs() -> list[tuple[str, float, np.ndarray]]:
    global _glyphs
    if _glyphs is None:
        _glyphs = sd._load_glyphs(GLYPH_DIR)
    return _glyphs


def read_timer(frame: np.ndarray, card_x: int, max_dist: float = 0.26) -> float | None:
    """Countdown of the card whose cost icon is at card_x, or None if there is none / unreadable.

    The countdown always has one decimal, so the digits without the dot are tenths.
    """
    gl = digit_glyphs(frame, card_x)
    if len(gl) < 2:
        return None
    s = ""
    for g in gl:
        ch, _ = sd.classify_glyph(g, None, max_dist, glyphs=load_glyphs())
        if ch is None or not ch.isdigit():
            return None
        s += ch
    return int(s) / 10.0


CARD_RIGHT_X = 1546   # cost-icon x of the rightmost deploy card
CARD_PITCH = 145.5    # distance between neighbouring cards
LABEL_BOX = (-20, 750, 22, 776)  # cost label "36" etc. relative to card x: x0, y0, x1, y1


def _label_patch(frame: np.ndarray, card_x: int) -> np.ndarray:
    x0, y0, x1, y1 = LABEL_BOX
    return frame[y0:y1, card_x + x0:card_x + x1].mean(axis=2).astype(np.float32)


def save_label(frame: np.ndarray, card_x: int, cost: str) -> Path:
    path = GLYPH_DIR / f"cost_{cost}.png"
    cv2.imwrite(str(path), _label_patch(frame, card_x).astype(np.uint8))
    return path


def find_card(frame: np.ndarray, cost: str, min_score: float = 0.8) -> int | None:
    """x of the card whose cost label is `cost` (template timer_digits/cost_<cost>.png), or None."""
    # Scan the whole card row: the hand is not always on the same grid (it shifts when it overflows).
    tmpl = cv2.imread(str(GLYPH_DIR / f"cost_{cost}.png"), cv2.IMREAD_GRAYSCALE).astype(np.float32)
    x0, y0, x1, y1 = LABEL_BOX
    row = frame[y0 - 6:y1 + 6, :].mean(axis=2).astype(np.float32)
    res = cv2.matchTemplate(row, tmpl, cv2.TM_CCOEFF_NORMED)
    _, score, _, loc = cv2.minMaxLoc(res)
    return int(loc[0] - x0) if score >= min_score else None


def read_all(frame: np.ndarray, cfg: dict) -> list[dict]:
    st = sd.detect_state(frame, cfg)
    return [{"x": c["x"], "timer": read_timer(frame, c["x"])} for c in st.get("cards", [])]


def _load(path: str) -> np.ndarray:
    p = ROOT / path if not Path(path).is_absolute() else Path(path)
    img = cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def _cfg() -> dict:
    return json.load(open(ROOT / "knowledge/profiles/mumu-cn.json", encoding="utf-8"))


def build() -> None:
    cfg = _cfg()
    samples: dict[str, list[tuple[float, np.ndarray]]] = {}
    for path, labels in LABELS.items():
        f = _load(path)
        cards = sd.detect_state(f, cfg).get("cards", [])
        for idx, text in labels.items():
            want = text.replace(".", "")
            gl = digit_glyphs(f, cards[idx]["x"])
            if len(gl) != len(want):
                print(f"skip {Path(path).name} card {idx}: {len(gl)} glyphs for {text}")
                continue
            for g, ch in zip(gl, want):
                v = cv2.resize(g.mask.astype(np.float32), sd.GLYPH_SIZE, interpolation=cv2.INTER_AREA)
                samples.setdefault(ch, []).append((g.w / g.h, v))
    GLYPH_DIR.mkdir(exist_ok=True)
    index = {"_comment": "Redeploy countdown digits on deploy cards, 16x24 averages from Run 30 shots (card_timer.py build).",
             "size": list(sd.GLYPH_SIZE), "glyphs": []}
    for ch in sorted(samples):
        asp = float(np.mean([a for a, _ in samples[ch]]))
        avg = np.mean([v for _, v in samples[ch]], axis=0)
        name = f"{ch}_0.png"
        cv2.imwrite(str(GLYPH_DIR / name), (avg * 255).astype(np.uint8))
        index["glyphs"].append({"file": name, "char": ch, "aspect": round(asp, 3), "samples": len(samples[ch])})
        print(f"{ch}: {len(samples[ch])} samples")
    missing = set("0123456789") - set(samples)
    if missing:
        print("missing digits:", "".join(sorted(missing)))
    (GLYPH_DIR / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")


def check(sets: dict) -> int:
    cfg = _cfg()
    bad = 0
    for path, labels in sets.items():
        f = _load(path)
        cards = sd.detect_state(f, cfg).get("cards", [])
        for idx, c in enumerate(cards):
            got = read_timer(f, c["x"])
            want = float(labels[idx]) if idx in labels else None
            ok = got == want
            bad += not ok
            print(f"{Path(path).name} card {idx} x={c['x']}: got {got} want {want} {'ok' if ok else 'NG'}")
    print("mismatches:", bad)
    return bad


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "build":
        build()
        return check(LABELS)
    if cmd == "check":
        return check(HOLDOUT)
    if cmd == "read":
        cfg = _cfg()
        for p in sys.argv[2:]:
            print(Path(p).name, read_all(_load(p), cfg))
        return 0
    raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
