"""Finalize Phase 1 independent dataset for Run 50:
- Verify total scheduled spawns in stage_spawns_jp.json
- Build complete Run 50 independent event timeline (JSON + CSV) combining video telemetry, verified kill transitions,
  print events, run50.mp4.log HUD transitions, and visual observations of initial 兵, Cloud Thieves, 財/cage, 餉事, extra fish, and victory.
"""
import csv
import json
import os

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
spawns = json.load(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/stage_spawns_jp.json", encoding="utf-8"))["spawns"]
print(f"Total scheduled spawns in jp-stage.json: {len(spawns)}")
by_key = {}
for s in spawns:
    by_key[s["key"]] = by_key.get(s["key"], 0) + 1
for k, v in sorted(by_key.items()):
    print(f"  {k}: {v}")

# Verified kill transitions from run50_kill_transitions_sheet.png (manually verified 100% visually!)
# Each entry: (kill_count, frame, est_game_t, note)
verified_kills = [
    (0, 35, 0.119, "Battle start"),
    (1, 246, 20.113, "Print #1 simultaneous kill"),
    (2, 263, 24.313, "Early kill after Print #1"),
    (5, 308, 32.188, "+3 kills burst on right column (Cloud Thieves Wave 2 / enemies, 3170 dmg)"),
    (6, 327, 36.980, "Right column kill (Cloud Thief / 3487 dmg)"),
    (8, 355, 39.348, "+2 kills"),
    (9, 377, 42.101, "Kill"),
    (10, 380, 42.762, "Kill"),
    (11, 395, 46.342, "Kill"),
    (12, 430, 51.629, "Kill"),
    (13, 546, 78.357, "Kill"),
    (14, 668, 107.728, "Kill"),
    (15, 672, 108.664, "Kill"),
    (17, 699, 113.235, "+2 kills"),
    (18, 705, 113.675, "Kill"),
    (21, 708, 114.391, "+3 kills burst"),
    (22, 741, 122.762, "Kill"),
    (23, 772, 130.528, "Kill"),
    (24, 842, 140.058, "Print #4 simultaneous kill"),
    (27, 848, 141.568, "+3 kills right after Print #4"),
    (28, 852, 142.441, "Kill"),
    (29, 1063, 175.374, "Kill"),
    (30, 1090, 180.699, "Print #5 kill"),
    (31, 1123, 187.728, "Kill"),
    (32, 1125, 188.223, "Kill"),
    (33, 1185, 198.136, "Kill"),
    (40, 1236, 200.339, "+7 kills mega burst (SilverAsh S3 + Ascalon S3 + Mantra S3)"),
    (41, 1238, 200.890, "Kill"),
    (42, 1271, 209.206, "Kill"),
    (43, 1377, 221.704, "Print #6 kill"),
    (44, 1414, 230.867, "Kill"),
    (45, 1443, 238.136, "Kill"),
    (46, 1508, 248.490, "Kill (seen in log at f=1508; HUD sheet caught next change at f=1608)"),
    (47, 1619, 269.325, "Kill"),
    (48, 1646, 272.243, "Kill"),
    (49, 1649, 273.014, "Kill"),
    (50, 1653, 273.951, "Kill"),
    (51, 1655, 274.446, "Kill"),
    (52, 1670, 278.522, "Kill"),
    (53, 1714, 282.983, "Kill"),
    (54, 1729, 284.304, "Kill"),
    (55, 1736, 286.067, "Kill"),
    (56, 1875, 306.186, "Penultimate scheduled enemy dies at (5,0)/(6,0)"),
    (57, 1892, 310.426, "Final scheduled enemy (fish/elite) dies on (6,0); 4 living 操戈 remain on board!"),
]

# Key observed Run 50 milestone events (purely independent video + run50.mp4.log + run.json)
key_events = [
    {"gt": 0.12, "err": 0.15, "frame": 38, "type": "battle_start", "category": "observed_fact",
     "summary": "戦闘開始。初期文字は4箇所: (0,0)財, (0,4)山, (0,5)財, (9,2)兵（黄黒縞枠・配置不可）。初期配置可能数5、コスト10、耐久1。", "evidence": "run50_full_f0038.png"},
    {"gt": 0.23, "err": 0.15, "frame": 50, "type": "deploy", "category": "observed_fact",
     "summary": "サイラッハ配置（右向き, deploy_left 5→4, cost 10→0）、イネス影配置（0.45s頃）。", "evidence": "run50_00_opening_0_25s.png"},
    {"gt": 4.58, "err": 0.15, "frame": 82, "type": "skill", "category": "observed_fact",
     "summary": "サイラッハS1発動（支援指令γ）。", "evidence": "run50_bing_thieves_0_20s.png"},
    {"gt": 8.10, "err": 0.15, "frame": 108, "type": "deploy", "category": "observed_fact",
     "summary": "クロージャ配置＋指揮センター＋クロージャS2（deploy_left 4→3）。", "evidence": "run50_00_opening_0_25s.png"},
    {"gt": 8.77, "err": 0.15, "frame": 128, "type": "deploy", "category": "observed_fact",
     "summary": "イネス(7,3)右向き配置（deploy_left 3→2）。", "evidence": "run50_00_opening_0_25s.png"},
    {"gt": 8.93, "err": 0.15, "frame": 144, "type": "deploy_skill", "category": "observed_fact",
     "summary": "凛御シルバーアッシュ(2,0)右向き配置＋S3発動（deploy_left 2→1）。", "evidence": "run50_00_opening_0_25s.png"},
    {"gt": 9.65, "err": 0.15, "frame": 162, "type": "deploy", "category": "observed_fact",
     "summary": "マントラ(6,2)右向き配置（deploy_left 1→0）。直後から右列の雲中墨賊・蝕を攻撃開始。", "evidence": "run50_bing_vanish_f162_181.png"},
    {"gt": 13.39, "err": 0.15, "frame": 192, "type": "gimmick", "category": "observed_fact",
     "summary": "書刀で左下(0,4)の「山」を抽出→(3,1)に「山」を設置（f=200 gt=14.38s）。", "evidence": "run50_00_opening_0_25s.png"},
    {"gt": 18.68, "err": 0.15, "frame": 224, "type": "retreat_deploy", "category": "observed_fact",
     "summary": "イネス撤退（deploy_left 0→1, cost 13）→ トラゴーディア(8,2)右向き配置（f=240 gt=19.45s, deploy_left 1→0）。", "evidence": "run50_00_opening_0_25s.png"},
    {"gt": 20.11, "err": 0.13, "frame": 246, "type": "print_1", "category": "observed_fact",
     "summary": "印字#1発動。0→1/57。(3,1)山が隆起。(0,0)財は(2,0)銀灰生存により抑止（餉事なし）。(0,5)財から餉事出現→約2.5sで自壊。(9,2)初期「兵」から操戈1体出現（f=254 gt=22.06s）、(9,2)兵は消滅せず残存。", "evidence": "run50_thieves_20_29s.png, run50_p1_0_0_wealth_20_27s.png, run50_0_5_all8prints.png"},
    {"gt": 27.29, "err": 0.13, "frame": 286, "type": "skill_knife", "category": "observed_fact",
     "summary": "トラゴーディアS3・マントラS3展開、書刀で(0,0)「財」を抽出して手札保持（cost 15→5）。", "evidence": "run50_thieves_20_29s.png"},
    {"gt": 32.19, "err": 0.13, "frame": 308, "type": "kills", "category": "observed_fact",
     "summary": "右列x=9で3170ダメージ炸裂、2→5/57（+3撃破）。雲中墨賊・蝕が撃破されるも(9,2)初期「兵」は依然としてそのまま残存。", "evidence": "run50_bing_9_2_micro_f298_315.png"},
    {"gt": 36.98, "err": 0.13, "frame": 327, "type": "kills", "category": "observed_fact",
     "summary": "Route 9雲中墨賊・蝕が36.0s待機終了後に移動開始するも36.98sに3487ダメージで撃破（5→6/57）。(9,2)兵は全く変化なし。", "evidence": "run50_bing_9_2_micro_f315_338.png"},
    {"gt": 39.68, "err": 0.13, "frame": 356, "type": "retreat_deploy", "category": "observed_fact",
     "summary": "クロージャ撤退→ホシグマ(6,1)下向き配置（41.88s）。46.45s銀灰撤退→スズラン(5,2)右向き配置。", "evidence": "run50_mid1_22_103s.png"},
    {"gt": 60.11, "err": 0.13, "frame": 464, "type": "print_2", "category": "observed_fact",
     "summary": "印字#2発動（12/57）。(0,5)餉事出現→自壊。(9,2)初期「兵」から操戈出現（直後にトラゴーディア等に撃破）。(0,0)は空枠。", "evidence": "run50_prints_1_to_8.png, run50_right_bing_history.png"},
    {"gt": 100.11, "err": 0.13, "frame": 633, "type": "print_3", "category": "observed_fact",
     "summary": "印字#3発動（13/57）。(0,5)餉事出現。(9,2)初期「兵」残存・操戈出現。Wave 3雲中墨賊・蝕が100-102s出現。", "evidence": "run50_wave3_thieves_101_141s.png"},
    {"gt": 136.70, "err": 0.13, "frame": 804, "type": "retreat_deploy", "category": "observed_fact",
     "summary": "サイラッハ撤退→新約エクシア配置＋配達座標設置（136.8s）。", "evidence": "run50_mid2_107_210s.png"},
    {"gt": 140.06, "err": 0.13, "frame": 842, "type": "print_4", "category": "observed_fact",
     "summary": "印字#4発動。23→24/57（直後141.6sに27/57, 142.4sに28/57）。(0,5)餉事出現。(9,2)兵残存。", "evidence": "run50_prints_1_to_8.png"},
    {"gt": 145.08, "err": 0.13, "frame": 884, "type": "skill_swap", "category": "observed_fact",
     "summary": "エクシアS3→撤退→イネス再配置→スズランS3。", "evidence": "run50_mid2_107_210s.png"},
    {"gt": 153.29, "err": 0.13, "frame": 948, "type": "deploy_wealth", "category": "observed_fact",
     "summary": "イネス撤退→アスカロン(5,0)右向き配置→手札の「財」を(6,0)に設置（f=964）。以後「財」は終了311.5sまで消滅せず(6,0)に残存。", "evidence": "run50_wealth_place_153s.png"},
    {"gt": 180.19, "err": 0.13, "frame": 1088, "type": "print_5", "category": "observed_fact",
     "summary": "印字#5発動（29→30/57）。(6,0)にトラゴーディアの檻なし→(6,0)「財」発動し餉事出現（181.7s）→186.5s上ゴール到達でDP+5（15→20）→192.0s頃に下赤箱(5,5)から追加魚1体出現！", "evidence": "run50_p5_wealth_cage_zoom.png, run50_p5_after_182_193s.png, run50_extra_fish_p5_p6.png"},
    {"gt": 197.86, "err": 0.13, "frame": 1184, "type": "burst_swap", "category": "observed_fact",
     "summary": "ホシグマ撤退/アスカロンS3/マントラS3→銀灰(6,1)再配置S3→クロージャ＋指揮センター一時展開→ケルシー配置。200.3sに33→40/57（+7大撃破）。", "evidence": "run50_mid2_107_210s.png"},
    {"gt": 212.90, "err": 0.13, "frame": 1316, "type": "redeploy", "category": "observed_fact",
     "summary": "ケルシーS3後、マントラ(4,1)右向き・トラゴーディア(3,1山の上)右向きに再配置、218.2sケルシー撤退。", "evidence": "run50_late_215_311s.png"},
    {"gt": 220.18, "err": 0.13, "frame": 1371, "type": "print_6", "category": "observed_fact",
     "summary": "印字#6発動（42→43/57）。(6,0)に檻なし→(6,0)「財」発動し餉事出現（222.0s）→226.4s上ゴール到達でDP+5（18→24）→234.9s頃に下赤箱(5,5)から追加魚2体目出現！この時点でx=9の(9,2..5)全4マスが「兵」に。", "evidence": "run50_p6_wealth_cage_zoom.png, run50_p6_after_222_233s.png, run50_extra_fish_p5_p6.png"},
    {"gt": 247.17, "err": 0.13, "frame": 1488, "type": "frog_bait", "category": "observed_fact",
     "summary": "銀灰(6,1)を旺財銅貨直前に撤退→バグパイプ(6,1)配置S3で銅貨2発目を受け249.2s撤退（DP41回収）。252.3sアスカロンS3。", "evidence": "run50_late_215_311s.png"},
    {"gt": 260.21, "err": 0.13, "frame": 1565, "type": "print_7", "category": "observed_fact",
     "summary": "【決定的発見】印字#7発動（46/57）。この瞬間、(6,0)にトラゴーディアの紫の檻が存在し占有！結果、(6,0)「財」は発動せず餉事ゼロ・DP+5なし・追加魚ゼロ（(0,5)餉事のみ出現→自壊）。", "evidence": "run50_p7_wealth_cage_zoom.png"},
    {"gt": 268.66, "err": 0.13, "frame": 1608, "type": "endgame_setup", "category": "observed_fact",
     "summary": "スズラン(5,1)上向き再配置・マントラS3→272.1sサイラッハ配置S1→278.5sスズランS3→283.0sトラゴーディアS3。46→55/57まで連続撃破。", "evidence": "run50_late_215_311s.png"},
    {"gt": 300.09, "err": 0.13, "frame": 1797, "type": "print_8", "category": "observed_fact",
     "summary": "【決定的発見】印字#8発動（55/57）。(6,0)に再びトラゴーディアの紫の檻が占有！結果、(6,0)「財」は発動せず餉事ゼロ・DP+5なし・追加魚ゼロ。(9,2..5)と(5,3)の「兵」群から操戈が大量出現。", "evidence": "run50_p8_wealth_cage_zoom.png"},
    {"gt": 306.19, "err": 0.13, "frame": 1875, "type": "kill_56", "category": "observed_fact",
     "summary": "55→56/57。直後308.7-309.7s(f=1885..1889)に(5,3)の操戈を撃破するも敵カウントは56/57のまま増加せず（操戈は57カウント外と直接実証）。", "evidence": "run50_victory_f1872_1903.png"},
    {"gt": 310.43, "err": 0.13, "frame": 1892, "type": "kill_57", "category": "observed_fact",
     "summary": "56→57/57到達！最終敵が(6,0)で撃破される。この時点で盤面右下に4体の操戈((6,3),(7,4),(7,5),(8,5))が生存中、(6,0)に「財」残存。", "evidence": "run50_full_f1892.png, run50_victory_f1872_1903.png"},
    {"gt": 311.53, "err": 0.13, "frame": 1896, "type": "victory", "category": "observed_fact",
     "summary": "57/57到達から+1.10s後に「作戦終了 MISSION ACCOMPLISHED」表示（4体の操戈が生存したまま勝利確定）。リザルト870確認（f=1920）。", "evidence": "run50_full_f1896.png, run50_endgame_270_315s.png"},
]

payload = {
    "trial": "run50",
    "video": "tmp/cc/rec/run50.mp4",
    "resolution": [800, 450],
    "fps": 4.0,
    "battle_frames": [35, 1903],
    "end_game_t": 311.528,
    "scheduled_spawns_total": len(spawns),
    "verified_kill_transitions": [
        {"kills": k, "frame": f, "est_game_t": t, "err_s": 0.13, "note": n}
        for k, f, t, n in verified_kills
    ],
    "key_events": key_events,
}

with open(os.path.join(OUT, "phase1_run50_events.json"), "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=2)

with open(os.path.join(OUT, "phase1_run50_events.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["gt", "err", "frame", "type", "category", "summary", "evidence"])
    w.writeheader()
    w.writerows(key_events)

print(f"Saved Phase 1 Run 50 independent dataset: {len(verified_kills)} kill transitions, {len(key_events)} milestone events.")
