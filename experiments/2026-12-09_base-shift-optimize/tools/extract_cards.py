import sys, os, json, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
from ocrb import ocr_boxes
R = sys.argv[1]; C = os.path.join(R, "cards"); os.makedirs(C, exist_ok=True)
pages = json.load(open(os.path.join(R, "pages.json")))
imgs = {p["file"]: cv2.imread(os.path.join(R, p["file"])) for p in pages}
X0, PITCH, RY = 480, 181, 350
cards = []
j = 0
while True:
    best = None
    for p in pages:
        L = X0 + PITCH * j - p["offset"]
        if L >= 474 and L + 172 <= 1598:
            m = min(L - 474, 1598 - L - 172)
            if best is None or m > best[0]: best = (m, p, L)
    if best is None: break
    _, p, L = best; im = imgs[p["file"]]
    for r in (0, 1):
        dy = r * RY
        k = f"c{j:03d}_{r}"
        card = im[95+dy:432+dy, L-4:L+172]
        if card.std() < 25:  # empty slot
            continue
        name = im[393+dy:430+dy, L+35:L+168]
        lvl = im[347+dy:390+dy, L+12:L+66]
        elite = im[288+dy:336+dy, L:L+62]
        def prep(x, s=3):
            x = cv2.resize(x, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
            g = cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)
            g = cv2.bitwise_not(g)
            return cv2.copyMakeBorder(g, 20, 20, 20, 20, cv2.BORDER_REPLICATE)
        cv2.imwrite(f"{C}/{k}_card.png", card)
        cv2.imwrite(f"{C}/{k}_name.png", prep(name))
        cv2.imwrite(f"{C}/{k}_lvl.png", prep(lvl, 2))
        cv2.imwrite(f"{C}/{k}_elite.png", elite)
        cards.append({"key": k, "col": j, "row": r, "page": p["file"], "x": L})
    j += 1
print(len(cards), "cards")
json.dump(cards, open(os.path.join(R, "cards.json"), "w"), indent=0)
