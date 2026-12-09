"""宣伝用ショート動画（縦 1080x1920）を、録画と数値カードから組み立てる。

素材はすべて残すので、文言や秒数は scenes.json を直して再実行すれば作り直せる。

  python build_short.py                # カード画像 → 各シーン mp4 → 結合（short.mp4）
  python build_short.py --cards-only   # カード画像だけ作り直す（確認用）

入力:
  scenes.json            シーンの並び（録画の区間・速さ・上の見出し・下のカード）
  ../plan.json ../roster.json ../name_ja.json ../before_after.json
  <REPO>/tmp/promo/*.mp4  録画（ak_recorder.py）
出力:
  <REPO>/tmp/promo/short/cards/*.png, scenes/*.mp4, short.mp4
"""

import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
NOTES = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(NOTES, "..", "..", ".."))
OUT = os.path.join(REPO, "tmp", "promo", "short")
CARDS = os.path.join(OUT, "cards")
SCN = os.path.join(OUT, "scenes")
for d in (OUT, CARDS, SCN):
    os.makedirs(d, exist_ok=True)

try:
    import imageio_ffmpeg

    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FFMPEG = "ffmpeg"

W, H = 1080, 1920
GAME_Y, GAME_H = 470, 608  # 16:9 の録画を置く帯
FONT_B = "C:/Windows/Fonts/NotoSansJP-VF.ttf"
FONT_SC = "C:/Windows/Fonts/NotoSansSC-VF.ttf"
BG = (14, 17, 24)
ACCENT = (0, 200, 255)
GOLD = (255, 196, 60)
WHITE = (240, 244, 250)
GREY = (150, 160, 175)

ROOM_JA = {"trade": "貿易所", "gold": "製造所(純金)", "rec1": "製造所(記録)", "rec2": "製造所(記録)", "rec3": "製造所(記録)",
           "rec4": "製造所(記録)", "ctrl": "制御中枢", "meet": "応接室", "office": "事務室", "pow1": "発電所", "pow2": "発電所", "pow3": "発電所"}


def font(size, sc=False, weight=700):
    f = ImageFont.truetype(FONT_SC if sc else FONT_B, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def load(name):
    return json.load(open(os.path.join(NOTES, name), encoding="utf-8"))


def text_center(d, y, s, f, fill):
    w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill)


def base_frame():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def card_title(lines, sub=None):
    """上の見出し（透明背景。録画の上に重ねる）"""
    im, d = base_frame()
    y = 120
    for i, s in enumerate(lines):
        f = font(78 if i == 0 else 64)
        text_center(d, y, s, f, WHITE if i == 0 else ACCENT)
        y += 100
    if sub:
        text_center(d, y + 10, sub, font(38, weight=500), GREY)
    return im


def card_bottom(kind, data):
    im, d = base_frame()
    top = GAME_Y + GAME_H + 50
    if kind == "steps":
        items = data["items"]
        for i, s in enumerate(items):
            y = top + 40 + i * 130
            d.rounded_rectangle((90, y, W - 90, y + 105), 18, fill=(28, 34, 48, 235), outline=ACCENT, width=3)
            d.text((130, y + 20), s, font=font(52), fill=WHITE)
    elif kind == "roster":
        r = load("roster.json")
        e2 = sum(1 for x in r if x["elite"] == 2)
        e1 = sum(1 for x in r if x["elite"] == 1)
        e0 = len(r) - e2 - e1
        text_center(d, top + 20, f"手持ち {len(r)}人を読み取り", font(66), WHITE)
        rows = [("昇進2", e2, GOLD), ("昇進1", e1, ACCENT), ("未昇進", e0, GREY)]
        for i, (lab, n, col) in enumerate(rows):
            y = top + 150 + i * 105
            d.text((150, y), lab, font=font(50), fill=col)
            bw = int(600 * n / len(r))
            d.rounded_rectangle((380, y + 10, 380 + max(bw, 8), y + 62), 10, fill=col)
            d.text((400 + max(bw, 8), y), f"{n}人", font=font(50), fill=WHITE)
        text_center(d, top + 480, "名前・レベル・昇進を画面から自動で", font(40, weight=500), GREY)
    elif kind == "skills":
        text_center(d, top + 20, data.get("head", "いま使える基地スキル"), font(60), WHITE)
        for i, (a, b) in enumerate(data["rows"]):
            y = top + 130 + i * 95
            d.text((140, y), a, font=font(46, weight=500), fill=GREY)
            w = d.textlength(b, font=font(52))
            d.text((W - 140 - w, y - 4), b, font=font(52), fill=GOLD if i == len(data["rows"]) - 1 else WHITE)
    elif kind == "shift":
        plan = load("plan.json")["shifts"][data["shift"]]
        ja = load("name_ja.json")
        text_center(d, top + 5, data["head"], font(56), ACCENT)
        keys = ["trade", "gold", "rec1", "rec2", "rec3", "rec4", "ctrl"]
        for i, k in enumerate(keys):
            y = top + 90 + i * 78
            d.text((60, y), ROOM_JA[k], font=font(34, weight=600), fill=GREY)
            s = "・".join(ja.get(n, n) for n in plan[k])
            size = 36
            while size > 22 and d.textlength(s, font=font(size, sc=True, weight=600)) > W - 360:
                size -= 1
            f = font(size, sc=True, weight=600)
            hl = data.get("highlight")
            d.text((330, y), s, font=f, fill=GOLD if hl == k else WHITE)
        if data.get("note"):
            text_center(d, top + 90 + 7 * 78 + 12, data["note"], font(38, weight=600), GOLD)
    elif kind == "apply":
        text_center(d, top + 30, "12部屋 × 2班 の交代表を", font(62), WHITE)
        text_center(d, top + 130, "AIがタップして入力", font(62), ACCENT)
        text_center(d, top + 260, data.get("sub", "名前を画面から読んで、探して、選ぶ"), font(40, weight=500), GREY)
    elif kind == "result":
        ba = load("before_after.json")
        text_center(d, top + 10, "基地の産出（理性換算 / 時）", font(48, weight=600), GREY)
        d.text((150, top + 110), "前", font=font(56), fill=GREY)
        d.text((330, top + 95), f"{ba['before']:.2f}", font=font(90), fill=GREY)
        d.text((150, top + 250), "後", font=font(56), fill=WHITE)
        d.text((330, top + 235), f"{ba['after']:.2f}", font=font(90), fill=GOLD)
        pct = (ba["after"] / ba["before"] - 1) * 100
        text_center(d, top + 400, f"+{pct:.0f}%", font(110), GOLD)
        if ba.get("card_note"):
            text_center(d, top + 545, ba["card_note"], font(32, weight=500), GREY)
    elif kind == "cta":
        text_center(d, top + 60, data.get("l1", "Claude Code × アークナイツ"), font(56), WHITE)
        text_center(d, top + 160, data.get("l2", "arknights-agent-lab"), font(52), ACCENT)
    return im


def render_cards(scenes):
    paths = {}
    for i, s in enumerate(scenes):
        im = Image.new("RGBA", (W, H), BG + (255,))
        # 帯の枠
        dd = ImageDraw.Draw(im)
        dd.rectangle((0, GAME_Y - 6, W, GAME_Y + GAME_H + 6), fill=(0, 0, 0, 255))
        dd.line((0, GAME_Y - 6, W, GAME_Y - 6), fill=ACCENT, width=4)
        dd.line((0, GAME_Y + GAME_H + 6, W, GAME_Y + GAME_H + 6), fill=ACCENT, width=4)
        # 録画の帯は透明にする（下に録画を敷く）
        hole = Image.new("RGBA", (W, GAME_H), (0, 0, 0, 0))
        im.paste(hole, (0, GAME_Y))
        im.alpha_composite(card_title(s["title"], s.get("sub")))
        b = s.get("bottom")
        if b:
            im.alpha_composite(card_bottom(b["kind"], b))
        p = os.path.join(CARDS, f"{i:02d}.png")
        im.save(p)
        paths[i] = p
    return paths


def ff(args):
    cmd = [FFMPEG, "-y", "-loglevel", "error"] + args
    subprocess.run(cmd, check=True)


def build_scene(i, s, card):
    out = os.path.join(SCN, f"{i:02d}.mp4")
    v = s["video"]
    src = os.path.join(REPO, "tmp", "promo", v["file"])
    dur = s["dur"]
    speed = v.get("speed", 1.0)
    span = dur * speed
    vf = (f"[0:v]trim=start=0:duration={span},setpts=(PTS-STARTPTS)/{speed},"
          f"scale={W}:{GAME_H},setsar=1[g];"
          f"color=c=black:s={W}x{H}:d={dur}[bg];[bg][g]overlay=0:{GAME_Y}[b];[b][1:v]overlay=0:0,fps=30,format=yuv420p[o]")
    ff(["-ss", str(v["start"]), "-i", src, "-loop", "1", "-t", str(dur), "-i", card, "-filter_complex", vf, "-map", "[o]",
        "-t", str(dur), "-c:v", "libx264", "-crf", "20", "-preset", "medium", out])
    return out


def main():
    scenes = json.load(open(os.path.join(HERE, "scenes.json"), encoding="utf-8"))
    cards = render_cards(scenes)
    if "--cards-only" in sys.argv:
        print("cards:", CARDS)
        return
    parts = [build_scene(i, s, cards[i]) for i, s in enumerate(scenes)]
    lst = os.path.join(SCN, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for p in parts:
            f.write(f"file '{p.replace(os.sep, '/')}'\n")
    final = os.path.join(OUT, "short.mp4")
    ff(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", final])
    print(final)


if __name__ == "__main__":
    main()
