"""Build Phase 3 independent empirical observation dataset (JSON & CSV).

Strictly separates directly observed visual facts ("observed_fact") from
inferences/hypotheses ("inference_hypothesis"). Never imports or consults
any simulator output or other AI analysis.
"""
import csv
import json
import os

EXP_DIR = "experiments/2026-12-11_cc-bokusen-shokaku"
TEL_DIR = os.path.join(EXP_DIR, "gemini_review_out", "telemetry")
DS_DIR = os.path.join(EXP_DIR, "gemini_review_out", "dataset")
os.makedirs(DS_DIR, exist_ok=True)


def load_summary(trial):
    with open(os.path.join(TEL_DIR, f"{trial}_summary_v2.json"), encoding="utf-8") as f:
        return json.load(f)


def load_tel_map(trial):
    m = {}
    with open(os.path.join(TEL_DIR, f"{trial}_telemetry_v2.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            m[int(r["frame"])] = r
    return m


def make_event(trial, video, frame, tel_map, event_type, target, pos, observation,
               confidence, evidence_image, fact_or_inference="observed_fact", t_err_override=None):
    r = tel_map.get(frame, {})
    vid_t = float(r["vid_t"]) if r.get("vid_t") not in (None, "") else None
    gt = float(r["est_game_t"]) if r.get("est_game_t") not in (None, "") else None
    terr = t_err_override if t_err_override is not None else (
        float(r["t_err"]) if r.get("t_err") not in (None, "") else 0.15
    )
    return {
        "trial": trial,
        "video_file": video,
        "video_t": round(vid_t, 3) if vid_t is not None else None,
        "frame": frame,
        "est_game_t": round(gt, 3) if gt is not None else None,
        "t_err": round(terr, 3),
        "event_type": event_type,
        "target": target,
        "pos": pos,
        "observation": observation,
        "fact_or_inference": fact_or_inference,
        "confidence": confidence,
        "evidence_image": evidence_image,
    }


def build_all():
    tmaps = {tr: load_tel_map(tr) for tr in ["water8", "shadow138", "D02", "E05", "E05b"]}
    sums = {tr: load_summary(tr) for tr in ["water8", "shadow138", "D02", "E05", "E05b"]}

    vids = {
        "water8": "tmp/cc/water8.mp4",
        "seven23": "tmp/cc/shadow138.mp4",
        "D02": "tmp/cc/film/D02/battle.mp4",
        "E05": "tmp/cc/film/E05/battle.mp4",
        "E05b": "tmp/cc/film/E05b/battle.mp4",
    }

    events = []

    # --- 1. Verified Kill Count Transitions (visually audited from *_kill_transitions_sheet.png) ---
    verified_kills = {
        "water8": [
            (58, "0/57", "戦闘画面開始（初期カウント 0/57）"),
            (359, "0->1/57", "第1回印字発動と同期して0->1/57。中央(3,2)字枠上の白面敵が赤く消滅"),
            (556, "1->2/57", "トラゴーディアS3展開直後に1->2/57"),
            (596, "2->3/57", "中央上部交戦中に2->3/57"),
            (644, "3->6/57", "右列x=9のウァン碁石連鎖爆発と同期し+3体同時撃破(3->6/57)"),
            (713, "6->7/57", "6->7/57"),
            (938, "7->8/57", "7->8/57"),
            (1068, "8->9/57", "8->9/57"),
            (1077, "9->11/57", "9->11/57 (+2)"),
            (1189, "11->12/57", "11->12/57"),
            (1240, "12->13/57", "12->13/57"),
            (1397, "13->14/57", "13->14/57"),
            (1417, "14->15/57", "14->15/57"),
            (1698, "15->17/57", "15->17/57 (+2; 8fps 2f安定検出)"),
            (1738, "17->18/57", "17->18/57"),
            (1840, "18->21/57", "第4回印字発動と同期して+3体一斉撃破(18->21/57)"),
            (1996, "21->23/57", "21->23/57 (+2)"),
            (2042, "23->24/57", "上側交戦(ダメージ2983/3281表示)中に23->24/57"),
        ],
        "seven23": [
            (53, "0/57", "戦闘画面開始（初期カウント 0/57）"),
            (383, "0->1/57", "第1回印字発動と同期して0->1/57"),
            (582, "1->2/57", "1->2/57"),
            (632, "2->3/57", "2->3/57"),
            (670, "3->6/57", "右列x=9のウァン碁石連鎖爆発と同期し+3体同時撃破(3->6/57)"),
            (740, "6->7/57", "6->7/57"),
            (934, "7->8/57", "7->8/57"),
            (1256, "8->9/57", "8->9/57"),
            (1372, "9->10/57", "9->10/57"),
            (1410, "10->11/57", "第3回印字発動と同期して10->11/57"),
            (1422, "11->12/57", "11->12/57"),
            (1487, "12->13/57", "12->13/57"),
            (1499, "13->14/57", "13->14/57"),
            (1541, "14->15/57", "14->15/57"),
            (1611, "15->16/57", "15->16/57"),
            (1669, "16->17/57", "16->17/57"),
            (1695, "17->18/57", "17->18/57"),
            (1835, "18->19/57", "18->19/57"),
            (1891, "19->22/57", "第4回印字発動と同期して+3体一斉撃破(19->22/57)"),
            (2119, "22->23/57", "中央攻撃炸裂中に22->23/57"),
        ],
        "D02": [
            (314, "0/57", "戦闘画面開始（初期カウント 0/57）"),
            (1552, "0->1/57", "第1回印字発動(bar=681)と同期して0->1/57。(3,2)字枠上の白面敵1体目が赤く消滅"),
            (2296, "1->2/57", "トラゴーディアS3展開直後に(3,1)付近で1->2/57"),
            (2444, "2->3/57", "(3,1)付近交戦中に2->3/57"),
            (2628, "3->6/57", "右列x=9のウァン碁石連鎖爆発(ダメージ752表示)で+3体同時撃破(3->6/57)"),
            (2892, "6->7/57", "6->7/57"),
            (3644, "7->8/57", "7->8/57"),
            (4821, "8->9/57", "8->9/57"),
            (5261, "9->10/57", "9->10/57"),
            (5401, "10->11/57", "第3回印字発動(bar=681)と同期して10->11/57"),
            (5448, "11->12/57", "11->12/57"),
            (5555, "12->13/57", "12->13/57"),
            (5612, "13->14/57", "13->14/57"),
            (5761, "14->15/57", "14->15/57"),
            (6335, "15->17/57", "15->17/57 (+2)"),
            (6677, "17->18/57", "17->18/57"),
            (7176, "18->21/57", "第4回印字発動(bar=681)と同期して+3体一斉撃破(18->21/57)"),
            (7722, "21->22/57", "21->22/57"),
            (8755, "22->23/57", "上防衛地点(4,-1)への魚侵入による作戦失敗と同時に22->23/57"),
        ],
        "E05": [
            (302, "0/57", "戦闘画面開始（初期カウント 0/57）"),
            (1539, "0->1/57", "第1回印字発動(bar=681)と同期して0->1/57"),
            (2260, "1->2/57", "1->2/57"),
            (2408, "2->3/57", "2->3/57"),
            (2591, "3->6/57", "右列x=9のウァン碁石連鎖爆発と同期し+3体同時撃破(3->6/57)"),
            (2855, "6->7/57", "6->7/57"),
            (3549, "7->8/57", "7->8/57"),
            (4774, "8->9/57", "8->9/57"),
            (5323, "9->11/57", "第3回印字発動(bar=681)と同期して+2体撃破(9->11/57)"),
            (5517, "11->12/57", "11->12/57"),
            (5520, "12->14/57", "12->14/57 (+2)"),
        ],
        "E05b": [
            (0, "14/57", "E05の続き録画開始（14/57, gt=107.342s, トラゴーディアHP 850/850）"),
            (294, "14->15/57", "14->15/57"),
        ],
    }

    kill_rows_csv = []
    for trial_key, klist in verified_kills.items():
        tel_key = "shadow138" if trial_key == "seven23" else trial_key
        sheet_img = f"gemini_review_out/telemetry/{tel_key}_kill_transitions_sheet.png"
        terr_def = 0.13 if tel_key in ("water8", "shadow138") else 0.06
        for fi, klabel, desc in klist:
            ev = make_event(
                trial=trial_key,
                video=vids[trial_key],
                frame=fi,
                tel_map=tmaps[tel_key],
                event_type="battle_start" if klabel in ("0/57", "14/57") else "kill_count_change",
                target=f"enemy_count({klabel})",
                pos=None,
                observation=desc,
                confidence="high",
                evidence_image=sheet_img,
                fact_or_inference="observed_fact",
                t_err_override=terr_def,
            )
            events.append(ev)
            kill_rows_csv.append({
                "trial": trial_key,
                "transition": klabel,
                "frame": fi,
                "video_t": ev["video_t"],
                "est_game_t": ev["est_game_t"],
                "t_err": ev["t_err"],
                "note": desc,
            })

    # --- 2. Print Activation Events (all 4 videos) ---
    for trial_key, tel_key in [("water8", "water8"), ("seven23", "shadow138"), ("D02", "D02"), ("E05", "E05")]:
        for pe in sums[tel_key]["print_events"]:
            fi = pe["frame"]
            events.append(make_event(
                trial=trial_key,
                video=vids[trial_key],
                frame=fi,
                tel_map=tmaps[tel_key],
                event_type="print_activation",
                target=f"print_cycle_{pe['print_index']}",
                pos=None,
                observation=f"第{pe['print_index']}回印字発動（ゲージ満タン690px到達→2.0秒減衰開始, bar_px={pe['bar_px']}, 理論時刻{pe['expected_game_t']}s）",
                confidence="high",
                evidence_image=f"gemini_review_out/telemetry/{tel_key}_telemetry_v2.csv",
                fact_or_inference="observed_fact",
                t_err_override=0.04 if tel_key in ("D02", "E05") else 0.13,
            ))

    # --- 3. Key Phase 2 Visual Observations (operators, gimmicks, fish, cages, defeat causes) ---
    key_obs = [
        # D02 key observations
        ("D02", "D02", 1500, "status_snapshot", "トラゴーディア", [4, 1],
         "選択パネル実測値: Lv90 ATK 286 / DEF 104 / ADF 15 / BLK 1 / HP 850/850（契約によるHP・ATK半減を直接確認）",
         "high", "gemini_review_out/samples/D02_f01500.png", "observed_fact", 0.06),
        ("D02", "D02", 1552, "gimmick_print_kill", "白面敵候補(enemy_1123_spsbr_2)", [3, 2],
         "第1回印字発動(gt=20.026s)と同フレームで(3,2)字枠上の1体目の白面敵が赤く消滅し0->1/57。印章落下アニメーションは0.44s後のf=1565(gt=20.464s)に視認",
         "high", "gemini_review_out/evidence/D02_20s_post_print_zoom.png", "observed_fact", 0.06),
        ("D02", "D02", 1649, "gimmick_glyph_effect", "山(0,4)および財(0,5)餉事", [0, 5],
         "第1回印字後に左下(0,4)が白い立体「山」に隆起、左下(0,5)「財」から黄色人型(餉事)が出現",
         "high", "gemini_review_out/evidence/D02_0_25s_sheet.png", "observed_fact", 0.06),
        ("D02", "D02", 2628, "gimmick_go_stone_chain", "ウァン碁石連鎖 -> 右列x=9敵群", [9, 3],
         "右列x=9のウァン碁石が縦に連鎖爆発(ダメージ752表示・金色縦帯エフェクト)、右列の敵3体を同時撃破(3->6/57)",
         "high", "gemini_review_out/evidence/D02_42s_3to6_closeup.png", "observed_fact", 0.06),
        ("D02", "D02", 4797, "device", "書刀(山抽出)", [0, 4],
         "書刀で左下(0,4)の「山」を抽出開始(gt=87.39s)、続いてf=4906(gt=88.99s)に(6,0)へ「山」を設置",
         "high", "gemini_review_out/evidence/D02_85_105s_sheet.png", "observed_fact", 0.06),
        ("D02", "D02", 5172, "status_snapshot", "マントラ", [2, 1],
         "選択パネル実測値: Lv90 ATK 466 / DEF 208 / ADF 15 / BLK 2 / HP 876/876、S3(39/40SP)",
         "high", "gemini_review_out/evidence/D02_85_105s_sheet.png", "observed_fact", 0.06),
        ("D02", "D02", 6030, "gimmick_cage", "トラゴーディアS3檻(中央)", [4, 3],
         "中央(4,3)にトラゴーディアS3の紫色の檻が生成され敵群を捕捉。f=6080(gt=115.71s)では右列碁石連鎖爆発と同時発生、f=6130(gt=117.37s)には(5,3)にも新規の檻が生成",
         "high", "gemini_review_out/evidence/D02_cage_6080_sheet.png", "observed_fact", 0.06),
        ("D02", "D02", 7995, "gimmick_mountain_loss", "山(6,0)消滅", [6, 0],
         "f=7742(gt=150.98s)時点では(6,0)に白い「山」が残存し右隣(7,0)に抜山が到達、f=7995(gt=155.00s)までに(6,0)の山が消滅",
         "high", "gemini_review_out/evidence/D02_140_168s_sheet.png", "observed_fact", 0.15),
        ("D02", "D02", 8550, "enemy_position", "魚(浪里玄条, 個体ID不明)", [4, 0],
         "トラゴーディア(4,1)の真上(4,0)に魚(浪里玄条)が視認(HP約80%)。左(3,0)でイネスが抜山をブロック中、右(5,0)に白色大型敵、右(6,0)に抜山",
         "high", "gemini_review_out/evidence/D02_intruder_micro.png", "observed_fact", 0.06),
        ("D02", "D02", 8754, "enemy_intrusion", "魚(浪里玄条, 個体ID不明)", [4, -1],
         "(4,0)の魚(HP約5割残存)が上防衛地点(4,-1)へ進入。全主力6名(ウァン・マントラ・マゼラン・イネス・トラゴーディア・クロージャ)は全員生存のまま、次フレームf=8755(gt=169.371s)で22->23/57と同時に作戦失敗",
         "high", "gemini_review_out/evidence/D02_intruder_micro.png", "observed_fact", 0.06),

        # water8 key observations
        ("water8", "water8", 495, "gimmick_go_stone_chain", "ウァン碁石連鎖(初回)", [9, 3],
         "gt=30.54sに右列x=9でウァン碁石の縦連鎖爆発が発生(ダメージ表示あり、この回では撃破数1/57のまま)",
         "high", "gemini_review_out/evidence/water8_0_45s_sheet.png", "observed_fact", 0.13),
        ("water8", "water8", 1308, "gimmick_glyph_effect", "左上(0,0)財および左下(0,5)財の餉事", [0, 0],
         "第3回印字後(gt=101.97s)、左上(0,0)と左下(0,5)の両方の「財」から黄色人型(餉事)が出現し、左上(0,0)の餉事は右(上防衛地点方向)へ移動",
         "high", "gemini_review_out/evidence/water8_85_105s_sheet.png", "observed_fact", 0.13),
        ("water8", "water8", 1930, "gimmick_mountain_loss", "山(6,0)消滅", [6, 0],
         "f=1926(gt=147.40s)まで(6,0)に残存していた白い「山」がf=1930(gt=147.95s)で消滅。雲中墨賊・蝕は周囲に不在で、右隣(7,0)に抜山が隣接し山方向へ動作していた",
         "high", "gemini_review_out/evidence/water8_mountain_loss_zoom.png", "observed_fact", 0.13),
        ("water8", "water8", 1944, "gimmick_glyph_write", "中央字枠「兵」出現", [3, 3],
         "中央の字枠(3,3)および(4,3)に赤文字「兵」が書き込まれているのを視認(gt=149.49s以降継続)",
         "high", "gemini_review_out/evidence/water8_140_defeat_sheet.png", "observed_fact", 0.13),
        ("water8", "water8", 2039, "gimmick_fish_surface", "魚(浪里玄条, 個体ID不明)", [4, 0],
         "f=2039(gt=155.71s)に(4,0)で青い波紋とともに魚の姿が出現開始、f=2040(gt=156.32s)で(4,0)に完全視認。同時に(3,1)->(3,2)、(6,0)、(8,0)にも別個体の魚が存在(盤面同時3〜4体)",
         "high", "gemini_review_out/evidence/water8_intruder_micro.png", "observed_fact", 0.18),
        ("water8", "water8", 2044, "enemy_intrusion", "魚(浪里玄条, 個体ID不明)", [4, -1],
         "(4,0)の魚が上防衛地点(4,-1)の青枠内へ完全突入(24/57、右側(6,0)にも別魚残存)。次フレームf=2045(vid=255.625s)で作戦失敗(MISSION FAILED)",
         "high", "gemini_review_out/evidence/water8_final_fish_dense.png", "observed_fact", 0.13),

        # seven23 (shadow138) key observations
        ("seven23", "shadow138", 1347, "status_snapshot", "マントラ", [2, 1],
         "選択パネル実測値: Lv90 ATK 466 / DEF 208 / ADF 15 / BLK 2 / HP 876/876、S3(39/40SP) — D02と完全同一",
         "high", "gemini_review_out/evidence/shadow138_85_105s_sheet.png", "observed_fact", 0.13),
        ("seven23", "shadow138", 2075, "gimmick_mountain_loss", "山(6,0)消滅および財抽出", [6, 0],
         "f=2018(gt=150.43s)まで残存していた(6,0)の山がf=2075(gt=152.63s)で消滅。また同区間で左上(0,0)の「財」を書刀抽出し手札に「財」(コスト0)を保持、バグパイプ撤退(残枠3->4)",
         "high", "gemini_review_out/evidence/shadow138_140_end_sheet.png", "observed_fact", 0.18),
        ("seven23", "shadow138", 2142, "battle_stop", "全主力生存・操作停止", None,
         "gt=157.42s(vid=267.76s)、23/57・耐久1・コスト-1・残枠4・手札に「財」残存のまま一時停止で録画終了(作戦失敗画面は未発生)。ウァン・マントラ・トラゴーディア・クロージャ・マゼラン系全員生存。tmp/cc/seven23final.jpgと完全同一フレームを確認",
         "high", "gemini_review_out/samples/shadow138_f02142.png", "observed_fact", 0.13),

        # E05 + E05b key observations
        ("E05", "E05", 5268, "operator_ko", "イネス", [3, 0],
         "f=5247(gt=98.29s)まで(3,0)で敵と交戦していたイネスが、撤退操作なしの状態でf=5268(gt=98.68s)に盤面から消失、カード欄にイネス(コスト13)再配置タイマー34.9sが出現し残枠が3->4へ増加（敵攻撃による撃破退場）",
         "high", "gemini_review_out/evidence/E05_97_100s_ines_leave.png", "observed_fact", 0.06),
        ("E05", "E05", 5487, "status_snapshot", "トラゴーディア", [4, 1],
         "選択パネル実測値: HP 850/850(満タン)、11/57、耐久1、残枠4。右上に魚(浪里玄条)の出現通知表示",
         "high", "gemini_review_out/samples/E05_f05487.png", "observed_fact", 0.06),
        ("E05b", "E05b", 117, "enemy_position", "魚(浪里玄条, 個体ID不明)", [3, 0],
         "イネス撃破で無人となった(3,0)に魚(浪里玄条)が居座り、隣接する(4,1)トラゴーディアと対峙。トラゴーディアHPバーは104/104px(100.0%, 850/850)満タン",
         "high", "gemini_review_out/evidence/E05b_trago_hp_drops_dense.png", "observed_fact", 0.06),
        ("E05b", "E05b", 459, "operator_ko", "トラゴーディア", [4, 1],
         "f=117(107.34s)からf=458(116.54s)までHP 100%(850/850)を維持していたトラゴーディアに、f=448〜456で隣接(3,0)の魚の攻撃動作に続き紫白色の炸裂エフェクトが直撃し、f=459(gt=116.594s)の1フレームでHPバーが100%->0%に完全消失、f=460以降カード欄に再配置タイマー122.0s出現（一撃撃破）",
         "high", "gemini_review_out/evidence/E05b_trago_oneshot_f444_462.png", "observed_fact", 0.06),
    ]

    for (tr, tel_k, fi, etype, tgt, pos, obs, conf, evimg, foi, terr) in key_obs:
        events.append(make_event(tr, vids[tr], fi, tmaps[tel_k], etype, tgt, pos, obs, conf, evimg, foi, terr))

    # Sort events by trial then est_game_t then frame
    trial_order = {"water8": 0, "seven23": 1, "D02": 2, "E05": 3, "E05b": 4}
    events.sort(key=lambda e: (trial_order.get(e["trial"], 99), e["est_game_t"] if e["est_game_t"] is not None else -1, e["frame"]))

    # Write observed_events.json
    with open(os.path.join(DS_DIR, "observed_events.json"), "w", encoding="utf-8") as f:
        json.dump(events, f, ensure_ascii=False, indent=2)

    # Write observed_events.csv
    csv_fields = ["trial", "video_file", "video_t", "frame", "est_game_t", "t_err",
                  "event_type", "target", "pos", "observation", "fact_or_inference", "confidence", "evidence_image"]
    with open(os.path.join(DS_DIR, "observed_events.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields)
        w.writeheader()
        for e in events:
            row = dict(e)
            row["pos"] = json.dumps(e["pos"]) if e["pos"] is not None else ""
            w.writerow(row)

    # Write kill_timelines_comparison.csv
    with open(os.path.join(DS_DIR, "kill_timelines_comparison.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["trial", "transition", "frame", "video_t", "est_game_t", "t_err", "note"])
        w.writeheader()
        w.writerows(kill_rows_csv)

    # Write clock_and_modes_summary.json
    clock_sum = {
        "print_gauge_empirical_model": {
            "bar_width_px_at_1600x900": 690,
            "charge_duration_sec": 38.0,
            "drain_duration_sec": 2.0,
            "full_period_sec": 40.0,
            "initial_charge_sec": 18.0,
            "print_activation_game_t_sec": [20.0, 60.0, 100.0, 140.0, 180.0],
            "measured_slow_speed_factor": 0.20,
            "log_clock_offset_median_sec": {"D02": 0.250, "E05": 0.360},
            "log_clock_max_drift_sec": {"D02": 1.107, "E05": 0.738},
        },
        "trials": {k: sums[k]["summary"] for k in sums},
    }
    with open(os.path.join(DS_DIR, "clock_and_modes_summary.json"), "w", encoding="utf-8") as f:
        json.dump(clock_sum, f, ensure_ascii=False, indent=2)

    print(f"Dataset built successfully: {len(events)} total events, {len(kill_rows_csv)} kill transitions")


if __name__ == "__main__":
    build_all()
