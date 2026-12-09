"""Base operator picker helper (MuMu CN 1600x900).

  picker.py read OUTPREFIX            -> names of the selected (blue-framed) cards on the first screen
  picker.py pick NAME [NAME...]        -> clear selection, then find and tap each name (scrolls), no confirm
"""
import sys, os, time, json, difflib, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"G:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/scripts")
import cv2, numpy as np
from ak_backend import open_backend
from daily_farm import load_cfg, to_ref_bgr
from ocrb import ocr_boxes

REPO = r"G:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab"
LOG = REPO + "/tmp/promo/actions.log"
TMP = REPO + "/tmp/promo/pick"
os.makedirs(TMP, exist_ok=True)
cfg = load_cfg(REPO + "/knowledge/profiles/mumu-cn.json")
ROSTER = [x["name"] for x in json.load(open(REPO + "/experiments/2026-12-09_base-shift-optimize/notes/roster.json", encoding="utf-8"))]
X0, PITCH, CW = 508, 184, 172
ROWS = [(402, 437), (753, 788)]
SEL_Y = [96, 444]  # name bars
ROW_TAP = [250, 580]


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write("%.3f%s%s%s" % (time.time(), chr(9), msg, chr(10)))


def grab(be):
    return to_ref_bgr(be.capture_full())


def shift_between(a, b):
    ga = cv2.cvtColor(a[100:800, 500:1590], cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(b[100:800, 500:1590], cv2.COLOR_BGR2GRAY)
    res = cv2.matchTemplate(ga, gb[:, :300], cv2.TM_CCOEFF_NORMED)
    _, mx, _, loc = cv2.minMaxLoc(res)
    return loc[0], mx


def tx(im):
    ls = im.get("lines") or []
    if isinstance(ls, dict):
        ls = [ls]
    return "".join(w["t"] for l in ls for w in (l["words"] if isinstance(l["words"], list) else [l["words"]]))


POOL = None
TARGETS = []


def best_name(t):
    t = re.sub(r"[\s·•・\-丨|，,、。.《》「」]", "", t)
    if not t:
        return None, 0.0
    pool = POOL or ROSTER
    if t in pool:
        return t, 1.0
    if POOL:
        firsts = [n for n in pool if n[0] == t[0]]
        if len(firsts) == 1:
            return firsts[0], 0.6
        tf = [n for n in firsts if n in TARGETS]
        if len(tf) == 1:
            return tf[0], 0.55   # the panel check after the tap catches a wrong guess
    sc = sorted(((difflib.SequenceMatcher(None, n.replace("·", ""), t).ratio(), n) for n in pool), reverse=True)
    if len(sc) > 1 and sc[0][0] - sc[1][0] < 0.05:
        return sc[0][1], 0.0  # ambiguous
    return sc[0][1], sc[0][0]


def cards_on(img, offset=None):
    """visible cards from the dark anchor mark of each card (row 1 band y 380-400): list of (k, row, L)"""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    d = (g[380:400, :] < 90).mean(0) > 0.8
    Ls = []
    st = None
    for x in range(470, 1600):
        if d[x] and st is None:
            st = x
        if not d[x] and st is not None:
            if 6 <= x - st <= 30:
                Ls.append(st - 16)
            st = None
    out = []
    for k, L in enumerate(Ls):
        if L >= 498 and L + CW <= 1600:
            for r in (0, 1):
                out.append((k, r, L))
    return out


def name_crop(img, L, r):
    y0, y1 = ROWS[r]
    c = img[y0 - 2:y1 + 2, L + 20:L + CW - 8]
    g = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY)
    m = g > 200
    ys, xs = np.where(m)
    if len(xs) < 15:
        return None
    x0, x1 = max(0, xs.min() - 4), min(g.shape[1], xs.max() + 5)
    yy0, yy1 = max(0, ys.min() - 4), min(g.shape[0], ys.max() + 5)
    t = 255 - g[yy0:yy1, x0:x1]
    t = cv2.resize(t, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    return t


def read_cards(img, offset, tag):
    cs = cards_on(img, offset)
    crops = [name_crop(img, L, r) for (k, r, L) in cs]
    W = max([c.shape[1] for c in crops if c is not None] + [10]) + 80
    rows, spans, y = [], [], 0
    for c in crops:
        if c is None:
            spans.append(None)
            continue
        h = c.shape[0]
        pad = np.full((h + 50, W), 255, np.uint8)
        pad[25:25 + h, 40:40 + c.shape[1]] = c
        rows.append(pad)
        spans.append((y + 25, y + 25 + h))
        y += h + 50
    texts = [""] * len(cs)
    if rows:
        sheet = np.vstack(rows)
        pth = f"{TMP}/{tag}_sheet.png"
        cv2.imwrite(pth, sheet)
        res = ocr_boxes([pth])[0]
        ls = res.get("lines") or []
        if isinstance(ls, dict):
            ls = [ls]
        for l in ls:
            ws = l["words"] if isinstance(l["words"], list) else [l["words"]]
            for w in ws:
                cy = w["y"] + w["h"] / 2
                for i, sp in enumerate(spans):
                    if sp and sp[0] - 10 <= cy <= sp[1] + 10:
                        texts[i] += w["t"]
                        break
    paths = []
    for (k, r, L) in cs:
        y0, y1 = ROWS[r]
        c = img[y0:y1, L + 30:L + CW - 6]
        c = cv2.resize(c, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        c = cv2.bitwise_not(cv2.cvtColor(c, cv2.COLOR_BGR2GRAY))
        c = cv2.copyMakeBorder(c, 20, 20, 20, 20, cv2.BORDER_REPLICATE)
        pth = f"{TMP}/{tag}_{k}_{r}_w.png"
        cv2.imwrite(pth, c)
        paths.append(pth)
    texts2 = [tx(im) for im in ocr_boxes(paths)] if paths else []
    out = []
    for i, ((k, r, L), t) in enumerate(zip(cs, texts)):
        n, scr = best_name(t)
        n2, scr2 = best_name(texts2[i]) if i < len(texts2) else (None, 0.0)
        if scr2 > scr:
            n, scr, t = n2, scr2, texts2[i]
        top = img[SEL_Y[r] - 4:SEL_Y[r] + 4, L + 20:L + 60].reshape(-1, 3).mean(0)
        sel = bool(top[0] > 170 and top[2] < 120)
        out.append({"k": k, "row": r, "L": L, "ocr": t, "name": n, "score": round(scr, 2), "selected": sel})
    return out


def panel_name(img):
    c = img[180:248, 25:330]
    c = cv2.resize(c, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    c = cv2.copyMakeBorder(c, 20, 20, 20, 20, cv2.BORDER_REPLICATE)
    pth = f"{TMP}/panel.png"
    cv2.imwrite(pth, c)
    return re.sub(r"[\s·]", "", tx(ocr_boxes([pth])[0]))


def to_start(be):
    prev = grab(be)
    for _ in range(60):
        be.drag_rel(520 / 1600, 560 / 900, 1590 / 1600, 560 / 900, duration_ms=120, force=True)
        time.sleep(0.35)
        cur = grab(be)
        if np.abs(cur[100:800, 500:1590].astype(int) - prev[100:800, 500:1590].astype(int)).mean() < 1.0:
            break
        prev = cur
    time.sleep(0.6)


def pick(be, targets, max_pages=48, passes=2):
    log("pick " + ",".join(targets))
    remaining = list(targets)
    found = {}
    be.click_rel(633 / 1600, 845 / 900, force=True)  # 清空选择
    time.sleep(0.8)
    for ps in range(passes):
        if not remaining:
            break
        f2, remaining = pick_pass(be, remaining, max_pages, ps)
        found.update(f2)
    return found, remaining


def pick_pass(be, remaining, max_pages, ps):
    remaining = list(remaining)
    found = {}
    to_start(be)
    img = grab(be)
    offset = 0
    for page in range(max_pages):
        cards = read_cards(img, offset, f"s{ps}p{page}")
        tapped = False
        for c in cards:
            if c["name"] in remaining and c["score"] >= 0.5:
                be.click_rel((c["L"] + CW / 2) / 1600, ROW_TAP[c["row"]] / 900, force=True)
                time.sleep(1.4)
                im2 = grab(be)
                pn = panel_name(im2)
                ok = pn == c["name"] or difflib.SequenceMatcher(None, pn, c["name"]).ratio() >= 0.5
                if not pn:
                    top = im2[SEL_Y[c["row"]] - 4:SEL_Y[c["row"]] + 4, c["L"] + 20:c["L"] + 60].reshape(-1, 3).mean(0)
                    ok = bool(top[0] > 170 and top[2] < 120)
                log(f"tap {c['name']} ocr={c['ocr']} panel={pn} ok={ok}")
                if not ok:
                    be.click_rel((c["L"] + CW / 2) / 1600, ROW_TAP[c["row"]] / 900, force=True)  # undo
                    time.sleep(1.4)
                    continue
                remaining.remove(c["name"])
                found[c["name"]] = c
                tapped = True
        if not remaining:
            break
        if tapped:
            img = grab(be)
        be.drag_rel(1450 / 1600, 560 / 900, 650 / 1600, 560 / 900, duration_ms=1400, end_hold_ms=350, force=True)
        time.sleep(0.6)
        cur = grab(be)
        dx, sc = shift_between(img, cur)
        if dx < 5:
            break
        offset += dx
        img = cur
    return found, remaining


if __name__ == "__main__":
    with open_backend(cfg) as be:
        if sys.argv[1] == "read":
            img = grab(be)
            cv2.imwrite(sys.argv[2] + ".png", img)
            cards = read_cards(img, 0, "read")
            print(json.dumps([c for c in cards if c["selected"]], ensure_ascii=False))
        elif sys.argv[1] == "start":
            to_start(be)
        elif sys.argv[1] == "pick":
            found, remaining = pick(be, sys.argv[2:])
            print(json.dumps({"found": list(found), "missing": remaining}, ensure_ascii=False))


# ---- rendered-name template fallback ----
from PIL import Image as _Img, ImageDraw as _Draw, ImageFont as _Font
_FONT = "C:/Windows/Fonts/NotoSansSC-VF.ttf"
_rcache = {}


def _render(name):
    if name in _rcache:
        return _rcache[name]
    f = _Font.truetype(_FONT, 64)
    try:
        f.set_variation_by_axes([600])
    except Exception:
        pass
    im = _Img.new("L", (64 * (len(name) + 2), 110), 0)
    d = _Draw.Draw(im)
    d.text((10, 10), name, font=f, fill=255)
    a = np.array(im)
    ys, xs = np.where(a > 128)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    _rcache[name] = a
    return a


def tight_bin(img, L, r):
    y0, y1 = ROWS[r]
    c = img[y0 - 2:y1 + 2, L + 20:L + CW - 8]
    g = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY)
    m = (g > 200).astype(np.uint8) * 255
    ys, xs = np.where(m > 0)
    if len(xs) < 15:
        return None
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def render_score(crop, name):
    t = _render(name)
    h, w = crop.shape
    th, tw = t.shape
    ar_c, ar_t = w / h, tw / th
    if abs(np.log(ar_c / ar_t)) > 0.25:
        return 0.0
    tt = cv2.resize(t, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
    cc = crop.astype(np.float32)
    tt -= tt.mean(); cc -= cc.mean()
    den = np.sqrt((tt * tt).sum() * (cc * cc).sum()) + 1e-6
    return float((tt * cc).sum() / den)


def render_find(img, targets):
    """best card per target by rendered-name correlation: {name: (score, second, k, r, L)}"""
    out = {}
    cs = cards_on(img)
    crops = [(k, r, L, tight_bin(img, L, r)) for (k, r, L) in cs]
    for n in targets:
        sc = sorted(((render_score(c, n), k, r, L) for (k, r, L, c) in crops if c is not None), reverse=True)
        if sc:
            out[n] = (sc[0][0], sc[1][0] if len(sc) > 1 else 0.0, sc[0][1], sc[0][2], sc[0][3])
    return out


# --- class filter (职业, top right of the picker). Full-res y of each class icon in the opened bar.
CLASS_Y = {"ALL": 113, "PIONEER": 175, "WARRIOR": 275, "TANK": 370, "SNIPER": 463,
           "CASTER": 550, "MEDIC": 650, "SUPPORT": 750, "SPECIAL": 842}
_ct = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/gd/character_table.json", encoding="utf-8"))
PROF = {v["name"]: v["profession"] for v in _ct.values() if isinstance(v, dict) and "name" in v}


def _bar_open(be):
    px = grab(be)[845, 1300]
    return px[0] > 150 and px[2] < 40   # 确认 shifts left (blue at x=1300) while the bar is open


def set_class(be, cls):
    for _ in range(4):
        if _bar_open(be):
            break
        be.click_rel(1555 / 1600, 50 / 900, force=True)   # open the bar
        time.sleep(1.5)
    else:
        raise RuntimeError("class bar did not open")
    be.click_rel(1550 / 1600, CLASS_Y[cls] / 900, force=True)
    time.sleep(1.5)
    for _ in range(4):
        if not _bar_open(be):
            break
        be.click_rel(1570 / 1600, 47 / 900, force=True)   # 收起
        time.sleep(1.5)
    log(f"class {cls}")


def end_pass(be, rem, found):
    for _ in range(5):
        be.drag_rel(1400 / 1600, 450 / 900, 500 / 1600, 450 / 900, duration_ms=150, force=True)
        time.sleep(0.3)
    time.sleep(2.0)
    img = grab(be)
    for c in read_cards(img, 0, "end"):
        if c["name"] in rem and c["score"] >= 0.5 and not c["selected"]:
            be.click_rel((c["L"] + CW / 2) / 1600, ROW_TAP[c["row"]] / 900, force=True)
            time.sleep(1.4)
            im2 = grab(be)
            pn = panel_name(im2)
            top = im2[SEL_Y[c["row"]] - 4:SEL_Y[c["row"]] + 4, c["L"] + 20:c["L"] + 60].reshape(-1, 3).mean(0)
            ok = (pn and difflib.SequenceMatcher(None, pn, c["name"]).ratio() >= 0.5) or (not pn and top[0] > 170 and top[2] < 120)
            log(f"end tap {c['name']} ocr={c['ocr']} panel={pn} ok={ok}")
            if ok:
                rem.remove(c["name"])
                found[c["name"]] = c
            else:
                be.click_rel((c["L"] + CW / 2) / 1600, ROW_TAP[c["row"]] / 900, force=True)
                time.sleep(1.4)
    return rem


def pick_filtered(be, targets, passes=2):
    log("pick_filtered " + ",".join(targets))
    be.click_rel(633 / 1600, 845 / 900, force=True)  # 清空选择
    time.sleep(1.0)
    groups = {}
    for t in targets:
        groups.setdefault(PROF.get(t, "ALL"), []).append(t)
    found, missing = {}, []
    global POOL, TARGETS
    for cls, names in groups.items():
        TARGETS = list(names)
        set_class(be, cls)
        POOL = [n for n in ROSTER if PROF.get(n) == cls] if cls != "ALL" else None
        rem = list(names)
        for ps in range(passes):
            if not rem:
                break
            f2, rem = pick_pass(be, rem, 20, ps)
            found.update(f2)
        if rem:
            rem = end_pass(be, rem, found)
        missing += rem
    POOL = None
    set_class(be, "ALL")
    return found, missing
