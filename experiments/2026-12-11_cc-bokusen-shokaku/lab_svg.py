"""Small standalone diagram, no external fonts or game art required."""

from collections import defaultdict
from lab_routes import TILES, cell
from lab_team import BANNED


def draw(s, path):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1210" height="750" viewBox="0 0 1210 750">',
        '<rect width="100%" height="100%" fill="#101923"/>',
        '<g font-family="Yu Gothic, sans-serif" text-anchor="middle">',
    ]

    def label(x, y, msg, color="#eef5ff", size=15):
        parts.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}">{msg}</text>'
        )

    def point(p):
        return 86 + p[0] * 77, 164 + p[1] * 77

    label(
        230,
        42,
        f"墨染めの書閣   /   {s['t']:.2f} s    DP {s['dp']}    残枠 {s['slots_left']}",
        size=21,
    )
    label(799, 42, "生存を仮定した推定位置  /  数字は出現 ID", "#f7c181")
    focus = {(x, y): n for x, y, n in s["focus"]}
    for p, t in TILES.items():
        x, y = point(p)
        k = t["tileKey"][5:]
        bg = {"MELEE": "#273c49", "RANGED": "#526382", "NONE": "#1a2531"}[
            t["buildableType"]
        ]
        border = {"end": "#55bfff", "start": "#ff855f", "flystart": "#ff855f"}.get(
            k, "#607585"
        )
        parts.append(
            f'<rect x="{x - 36}" y="{y - 36}" width="72" height="72" rx="6" fill="{bg}" stroke="{border}"/>'
        )
        label(x - 16, y - 19, f"{p[0]},{p[1]}", "#bacfdf", 12)
        if p in focus:
            label(x + 22, y - 18, f"×{focus[p]}", "#75efbf", 13)
        if p in BANNED:
            label(x, y + 4, "×", "#ff9278", 25)
        if t["glyph"] or k in ("start", "end", "flystart", "telin", "telout", "hole"):
            label(
                x,
                y + 30,
                s.get("glyphs", {}).get(f"{p[0]},{p[1]}", t["glyph"]) or k,
                "#edce89",
                12,
            )
    for i, (n, u) in enumerate(s["units"].items()):
        x, y = point(u["pos"])
        arrow = {"up": "↑", "down": "↓", "right": "→", "left": "←"}[u["facing"]]
        label(x, y + 4, n[:2] + arrow, "#7ffff0", 16)
        label(
            1055,
            126 + 32 * i,
            f"{n} {arrow}  " + ("S" + str(u["slot"]) if u["slot"] else "通常"),
            "#7ffff0",
        )
    grouped = defaultdict(list)
    for e in s["enemies"]:
        grouped[cell(e["xy"])].append(
            ("字" if e.get("invulnerable") else "") + str(e["id"])
        )
    for p, ids in grouped.items():
        x, y = point(p)
        label(x, y + 16, " ".join(ids), "#ffae89", 12)
    for i, line in enumerate(
        [
            "青灰＝高台　暗緑＝地上",
            "濃紺＝配置不可",
            "赤枠＝出現　青枠＝防衛",
            "×数字＝重なる射程数",
            "字＋ID＝文字化の仮説",
            "撃破・自動ブロック未反映",
        ]
    ):
        label(1055, 390 + i * 35, line, "#bbcfdc")
    label(
        465,
        683,
        "赤い×は契約で配置不可と判明したマス。範囲内でも攻撃できるとは限りません。",
        "#becfde",
    )
    parts.append("</g></svg>")
    path.write_text("\n".join(parts), encoding="utf8")
