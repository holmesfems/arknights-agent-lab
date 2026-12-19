"""Write the annotated #218 device transcript. Run from this directory."""
import json
from pathlib import Path


def best_rows(rows, bind=219.4):
    out = []
    for original in rows:
        r = original.copy()
        t, n = r["t"], r["name"]

        def change(cue, why, **fields):
            if "t" in fields:
                why += f"。元動画の操作は戦闘{t}秒。video_tは変更後の時刻に近い参考位置"
            r.update(cue=cue, note="実機検証案。"+why, confidence="low", **fields)

        if n == "碁石" and t in (149, 175.1, 177.5, 258.6, 285.6):
            continue
        if t == 118.1 and n == "碁石":
            change("通常は(7,1)。そこに檻がある時だけ下の(7,2)に碁石", "檻による配置失敗を避ける。檻は撤退させない")
        elif t == 142.6 and n == "イーサン":
            change("テキサス撤退後、青門左(3,0)にイーサン→。149秒の石は省く",
                   "(5,0)の檻で魚を保持しながら出口を拘束する", pos=[3, 0])
        elif t == 144.1:
            change("上段(6,0)に碁石", "イーサン移動後も元のマスに置く")
        elif t == 163.7:
            change("163.6秒のDPが16以下なら164.5秒、それ以外は163.7秒にイーサンS2",
                   "実機コスト84乱数で早い魚漏れを減らした分岐。DPは目印で、実機では未検証")
        elif t == 172.9:
            change("右上(8,0)の石を撤去。2個目は置かない", "チルチャックの配置先を空けて2コスト節約")
        elif t == 175.1:
            change("旗スキルのみ発動。177.5秒の撤去もなし", "2個目の碁石を省いて中枢のコストを確保")
        elif t == 179.7 and n == "サイラッハ":
            change("印字を受ける前にサイラッハを撤退", "179.67秒の撃破前にコスト回収", t=179.4, video_t=350.1)
        elif t == 179.7 and n == "チルチャック":
            change("再配置可能になったら(8,0)にチルチャック←", "179.8秒まで再配置待ち", t=179.9, video_t=354.6)
        elif t == 229.3:
            change("イーサンS2を発動", "魚が青門へ抜ける前に拘束を開始", t=bind,
                   video_t={219:456.6, 219.4:457.1, 222:459.7}[bind])
        elif t == 238.1 and r["op"] == "deploy":
            out.extend([
                dict(t=238.1, video_t=487.87, op="deploy", name="イネス", pos=[8, 0], facing="left",
                     cue="ケルシー撤退直後に(8,0)イネス←", confidence="low",
                     note="実機検証案。先にイネスに銅銭を誘導し、銀灰の回収を後に残す"),
                dict(t=246.3, video_t=497.2, op="retreat", name="イネス", pos=[8, 0],
                     cue="銅銭2発の射出を見てイネス撤退", confidence="low",
                     note="実機検証案。初弾着弾は計算上246.55秒。video_tは参考位置"),
            ])
            change("イネス撤退直後に同じ(8,0)に銀灰←", "2回目の銅銭を引きつける", t=246.3, video_t=497.2)
        elif t == 238.1 and r["op"] == "skill":
            change("銀灰配置直後にS3", "配置後に9DPを回収しマントラの費用を確保", t=246.3, video_t=497.2)
        elif t == 246.5 and r["op"] == "retreat":
            change("次の銅銭2発が飛んだら銀灰撤退", "248.25秒の着弾を避ける", t=247.8, video_t=508.2)
        elif t == 246.5 and n == "テキサス":
            change("銀灰撤退後、青門右(5,0)にテキサス←",
                   "銅銭を避けてから配置し、拘束切れにスタンを合わせる",
                   pos=[5, 0], t=247.8, video_t=508.2)
        elif t == 247.5:
            change("テキサスS2が点灯したら発動", "配置から2.1秒待ち、拘束切れを補う", t=249.9, video_t=524.7)
        elif t == 248.3:
            change("(5,0)からテキサス撤退", "スキルのコスト回収後に撤退",
                   t=250.7, video_t=525.9, pos=[5, 0])
        elif t == 291.5:
            change("鳥の攻撃前にウァン撤退。258.6秒と285.6秒の石は省く",
                   "251.6秒の撃破前にコストを戻し、イーサンとの競合を避ける", t=250.4, video_t=525.6)
        elif t == 251.9:
            change("テキサス撤退後、配置可能になったら(4,1)にマントラ→",
                   "撤退分でコストを確保し早めに攻撃する", t=251.0, video_t=526.2)
        elif t == 262 and n == "アスカロン":
            change("生存していればアスカロンS2", "銅銭誘導に失敗すると倒れる可能性あり。未到達")
        elif t >= 307 and r.get("pos") == [3, 0]:
            cue = f"(3,1)から{n}撤退" if r["op"] == "retreat" else f"(3,1)に{n}→"
            change(cue, "(3,0)のイーサンを維持するため1マス下へ。未到達で射程・占有は未確認", pos=[3, 1])
        out.append(r)
    return sorted(out, key=lambda r: r["t"])


if __name__ == "__main__":
    rows = json.loads(Path("v2_checked.json").read_text(encoding="utf-8"))
    lines = [json.dumps(row, ensure_ascii=False) for row in best_rows(rows)]
    Path("v2_best.json").write_text("[\n  " + ",\n  ".join(lines) + "\n]\n", encoding="utf-8")
