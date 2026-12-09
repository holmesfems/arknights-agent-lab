"""Set queue 1 / queue 2 of the room shown in the queue editor, then optionally go to the next room.

  room_apply.py TAG "q1 names,comma" "q2 names,comma" [--next] [--only q1|q2]
"""
import sys, os, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import picker as P
from ocrb import ocr_boxes

REPO = P.REPO
OUT = REPO + "/tmp/promo/apply"
os.makedirs(OUT, exist_ok=True)
QROW = {"q1": 517, "q2": 717}


def title(be, tag):
    img = P.grab(be)
    p = f"{OUT}/{tag}_title.png"
    c = img[55:105, 320:760]
    c = cv2.resize(c, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(p, c)
    t = P.tx(ocr_boxes([p])[0])
    return t, img


def do_queue(be, tag, q, names):
    be.click_rel(640 / 1600, QROW[q] / 900, force=True)
    time.sleep(2.5)
    img = P.grab(be)
    cv2.imwrite(f"{OUT}/{tag}_{q}_old.png", img)
    b, g, r = [int(v) for v in img[845, 1475]]
    if not (b > 150 and r < 90):
        return {"queue": q, "want": names, "found": [], "missing": names, "confirmed": False, "error": "picker not open"}
    old = [c for c in P.read_cards(img, 0, f"{tag}{q}old") if c["selected"]]
    found, missing = P.pick_filtered(be, names)
    res = {"queue": q, "old_read": [(c["name"], c["score"]) for c in old], "want": names,
           "found": list(found), "missing": missing}
    if missing:
        cv2.imwrite(f"{OUT}/{tag}_{q}_missing.png", P.grab(be))
        res["confirmed"] = False
        return res
    be.click_rel(1475 / 1600, 845 / 900, force=True)
    time.sleep(2.5)
    res["confirmed"] = True
    return res


if __name__ == "__main__":
    tag = sys.argv[1]
    q1 = [n for n in sys.argv[2].split(",") if n]
    q2 = [n for n in sys.argv[3].split(",") if n]
    only = None
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1]
    with P.open_backend(P.cfg) as be:
        t, img = title(be, tag)
        out = {"tag": tag, "title": t, "queues": []}
        P.log(f"room {tag} ({t})")
        for q, names in (("q1", q1), ("q2", q2)):
            if only and q != only:
                continue
            r = do_queue(be, tag, q, names)
            out["queues"].append(r)
            if not r["confirmed"]:
                break
        cv2.imwrite(f"{OUT}/{tag}_after.png", P.grab(be))
        if "--next" in sys.argv and all(r["confirmed"] for r in out["queues"]):
            be.click_rel(1428 / 1600, 417 / 900, force=True)
            time.sleep(2.0)
        print(json.dumps(out, ensure_ascii=False))
        with open(f"{OUT}/log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(out, ensure_ascii=False) + "\n")
