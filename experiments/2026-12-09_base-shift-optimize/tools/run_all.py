"""Apply plan.json to every room in the queue editor (starts on 控制中枢 = room 1)."""
import sys, os, time, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import picker as P
import room_apply as RA

plan = json.load(open(P.REPO + "/experiments/2026-12-09_base-shift-optimize/notes/plan.json", encoding="utf-8"))["shifts"]
ORDER = [("ctrl", "控制"), ("meet", "会客"), ("rec1", "制造站1"), ("gold", "制造站2"), ("rec2", "制造站3"),
         ("rec3", "制造站4"), ("rec4", "制造站5"), ("trade", "贸易"), ("pow1", "发电站1"), ("pow2", "发电站2"),
         ("pow3", "发电站3"), ("office", "办公")]
start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
skip_q1_first = "--ctrl-q2-only" in sys.argv

def roomno(be, rid):
    im = P.grab(be)[60:110, 1180:1340]
    im = cv2.resize(im, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(f"{RA.OUT}/{rid}_roomno.png", im)
    rn = P.tx(P.ocr_boxes([f"{RA.OUT}/{rid}_roomno.png"])[0])
    m = re.search(r"(\d+)\s*/\s*13", rn)
    return int(m.group(1)) if m else None


with P.open_backend(P.cfg) as be:
    for i, (rid, key) in enumerate(ORDER):
        if i < start:
            continue
        t, _ = RA.title(be, rid)
        norm = t.replace(" ", "").translate(str.maketrans({"弓": "3", "了": "3", "S": "5", "s": "5", "l": "1", "I": "1", "丨": "1", "Z": "2", "z": "2"}))
        ok = key in norm or (key[:-1] in norm and key[-1] in norm)
        if not ok:
            im = P.grab(be)[60:110, 1180:1340]
            im = cv2.resize(im, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            cv2.imwrite(f"{RA.OUT}/{rid}_roomno.png", im)
            rn = P.tx(P.ocr_boxes([f"{RA.OUT}/{rid}_roomno.png"])[0])
            m = __import__("re").search(r"(\d+)\s*/\s*13", rn)
            ok = bool(m and int(m.group(1)) == i + 1)
            t = t + f" [room {rn}]"
        rec = {"room": rid, "title": t, "title_ok": ok, "queues": []}
        if not ok:
            rec["stop"] = "title mismatch"
            print(json.dumps(rec, ensure_ascii=False), flush=True)
            break
        P.log(f"room {rid} ({t})")
        for q, team in (("q1", plan[0][rid]), ("q2", plan[1][rid])):
            if skip_q1_first and i == start and q == "q1":
                continue
            r = RA.do_queue(be, rid, q, team)
            rec["queues"].append(r)
            if not r["confirmed"]:
                break
        cv2.imwrite(f"{RA.OUT}/{rid}_after.png", P.grab(be))
        print(json.dumps(rec, ensure_ascii=False), flush=True)
        with open(f"{RA.OUT}/log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if not all(q["confirmed"] for q in rec["queues"]):
            break
        for _ in range(3):
            be.click_rel(1428 / 1600, 417 / 900, force=True)  # 》 next room
            time.sleep(2.5)
            if roomno(be, rid) != i + 1:
                break
