"""Check named card decisions on saved images only, with no device connection."""
import json
from pathlib import Path

import cv2
import numpy as np

from opening_hand import OpeningHand, ReviewNeeded, unique_ready


W = "ウィシャデル"
SILVER = "凛御シルバーアッシュ"
TIN = "ブリキ"
KROOS = "寒芒クルース"
FANG = "フェン"
SHU = "シュウ"
LAPPLAND = "ラップランド"
WARF = "ワルファリン"
DEVICE = "装置（初期コスト5）"
MATSU = "マツキリ"
EXU = "エクシア"
CLICK = "カシャ"

# Each assertion is an operator and their current 1-based hand position.
# None means that deployment should be refused, including for cards on cooldown.
CASES = [
    (274, [DEVICE, FANG, MATSU, TIN, W], {
        274: {MATSU: 3, FANG: 2, W: None, TIN: None},
        275: {MATSU: 3, W: None, TIN: None},
        277: {TIN: None, MATSU: None, FANG: 2},
        279: {TIN: 3, MATSU: None},
    }),
    (334, [DEVICE, FANG, MATSU, EXU, TIN, W], {
        334: {MATSU: 3, EXU: None, TIN: None, W: None},
        336: {EXU: None, TIN: None, FANG: None},
        338: {MATSU: 3, EXU: None, TIN: 5, W: None},
        341: {EXU: None, TIN: 5, W: None},
        342: {MATSU: 3, EXU: None, TIN: 4, W: None},
        344: {MATSU: None, EXU: None, W: None},
        345: {FANG: 2, EXU: None, TIN: 4, W: None},
    }),
    (407, [FANG, TIN, WARF, CLICK, W], {
        407: {FANG: 1, WARF: None, W: None},
        408: {TIN: 1, CLICK: 2, FANG: None, WARF: None, W: None},
        409: {TIN: 1, CLICK: 2, W: None},
    }),
    (459, [FANG, KROOS, SILVER, TIN, LAPPLAND, WARF, W], {
        459: {FANG: 1, W: None},
        460: {KROOS: 2, W: None},
        462: {KROOS: 2, W: None},
        463: {KROOS: None, W: None, LAPPLAND: 4},
        464: {LAPPLAND: 4, W: None},
        465: {KROOS: None, W: None},
        466: {KROOS: None, W: 6},
        467: {KROOS: None, W: None, WARF: 5},
    }),
    (540, [FANG, TIN, W], {
        540: {FANG: 1, W: None, TIN: None},
        541: {FANG: None},
        543: {FANG: 1},
        545: {TIN: None},
        550: {TIN: 1},
    }),
    (614, [FANG, SILVER, TIN, SHU, W], {
        614: {W: None, SHU: None, SILVER: None},
        615: {W: 1, TIN: 2, SHU: 3, FANG: None, SILVER: None},
        616: {TIN: 1, FANG: 2, W: None, SHU: None, SILVER: None},
        618: {TIN: 1, FANG: 2, W: None},
        620: {FANG: 1, W: None},
        622: {FANG: 1, W: None},
        623: {W: 3, TIN: None},
        624: {W: None, SILVER: None},
        627: {SILVER: None},
        628: {SILVER: 1, TIN: None},
        630: {SILVER: 1, TIN: None, SHU: None},
    }),
]


def check_local(folder: Path):
    profile = json.loads((folder / "mumu-jp.local.json").read_text(encoding="utf-8-sig"))

    def read(i):
        path = folder / "shots" / f"{i:04d}.jpg"
        bgr = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

    accepted = refused = 0
    for first, names, cases in CASES:
        hand = OpeningHand(read(first), profile, names)
        for i in {274: (276,), 334: (335, 337, 340), 540: (544, 548), 614: (617, 619, 631)}.get(first, ()):
            try:
                hand.read(read(i))
            except ReviewNeeded:
                refused += 1
            else:
                raise ValueError(f"accepted an open selection panel in frame {i}")
        for i, wanted in cases.items():
            cards = hand.read(read(i))
            for name, position in wanted.items():
                try:
                    x = unique_ready(cards, name)
                except ReviewNeeded:
                    if position is not None:
                        raise
                    refused += 1
                else:
                    if position is None or x != cards[position - 1]["x"]:
                        raise ValueError(f"frame {i}, unexpected position for {name}")
                    accepted += 1
    return accepted, refused


if __name__ == "__main__":
    work = Path(__file__).resolve().parents[2] / "tmp" / "is5-20261223" / "work"
    print("Accepted and refused", check_local(work))
