import sys, os, json, difflib, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
from ocrb import ocr_boxes
R = sys.argv[1]; C = os.path.join(R, "cards")
cards = json.load(open(os.path.join(R, "cards.json")))
gd = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gd", "character_table.json"), encoding="utf-8"))
names = {}
for cid, v in gd.items():
    if cid.startswith("char_") and v.get("profession") not in ("TOKEN", "TRAP"):
        names.setdefault(v["name"], (cid, int(str(v["rarity"]).replace("TIER_", "")) if "TIER" in str(v["rarity"]) else v["rarity"] + 1, v["profession"]))
def text_of(im):
    ls = im.get("lines") or []
    if isinstance(ls, dict): ls = [ls]
    out = []
    for l in ls:
        ws = l["words"] if isinstance(l["words"], list) else [l["words"]]
        out += [w["t"] for w in ws]
    return "".join(out)
nm = ocr_boxes([f"{C}/{c['key']}_name.png" for c in cards])
lv = ocr_boxes([f"{C}/{c['key']}_lvl.png" for c in cards], lang="ja")
allnames = list(names)
for c, a, b in zip(cards, nm, lv):
    t = re.sub(r"[\s·•・\-丨|]", "", text_of(a))
    c["ocr_name"] = t
    # exact / substring / fuzzy match
    cand = [n for n in allnames if n == t]
    if not cand:
        cand = sorted(allnames, key=lambda n: -difflib.SequenceMatcher(None, n, t).ratio())[:3]
    c["name"] = cand[0]; c["match"] = round(difflib.SequenceMatcher(None, cand[0], t).ratio(), 2)
    c["alts"] = cand[1:3]
    c["id"], c["rarity"], c["prof"] = names[cand[0]]
    d = re.sub(r"\D", "", text_of(b))
    c["ocr_lvl"] = text_of(b); c["level"] = int(d) if d and 1 <= int(d) <= 90 else None
json.dump(cards, open(os.path.join(R, "cards.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
bad = [c for c in cards if c["match"] < 1 or c["level"] is None]
print("cards", len(cards), "uncertain", len(bad))
for c in bad: print(c["key"], repr(c["ocr_name"]), "->", c["name"], c["match"], c["alts"], "lvl", repr(c["ocr_lvl"]), c["level"])
