# Goal 2.75 独立映像監査報告書：戦闘再現失敗の原因特定と実機実験設計

- **監査実施**: Antigravity (Gemini 独立映像監査・第二次)
- **対象**: アークナイツ 危機契約「墨染めの書閣」評価値870 戦闘シミュレータ Goal 2.75 (`g275/`)
- **制約遵守**: 実機操作なし・シミュレータ本体および既存資料/録画/旧ツールへの変更なし・他AI監査結果の非参照・独立観測先行（Phase 1〜3の独立観測データを確定・保存してから `g275/` および `HUMAN_RULINGS.md` と照合）
- **関連成果物**:
  - 最小限の実機実験計画（上位5件）: [GEMINI_GOAL3_EXPERIMENTS.md](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/GEMINI_GOAL3_EXPERIMENTS.md)
  - 監査データ・根拠画像・解析スクリプト一式: [gemini_review_g275_out/](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out)

---

## エグゼクティブサマリーと最終判断

### 最終判断：**D（重大な再現不具合の修正を優先）**
※オフライン修正と既存録画での回帰回復を完了した後に、**C（最小5件の実機仕様検証：[GEMINI_GOAL3_EXPERIMENTS.md](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/GEMINI_GOAL3_EXPERIMENTS.md)）** へ移行する2段階進行を推奨する。

**判断根拠（なぜ現時点で C ではなく D が先か）**:
開発者レポート（[g275/REPORT.md](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/g275/REPORT.md)）は「実機検証（C）優先」としたが、今回の独立映像監査によって、**未解決とされていた主要問題の多くが「既存録画の精査だけで原因を特定できるシミュレータ側の再現不具合」である**ことが判明した。

1. **Run 50 の 0/384 全敗の真因を既存映像から特定（Phase 1・4）**: `C+`/`Q` では初期 `(9,2)`「兵」由来の操戈2体が `36.9〜38.5秒` に `(7,3)/(7,2)` へ到達してトラゴーディアの攻撃対象を奪い、挟潮・来 `#7`/`#9` が生存して `(9,3)`・`(9,4)` に「兵」を書き込んだ結果、`110.5秒` に操戈2体が侵入して全滅する。しかし実戦映像 `run50.mp4` では、操戈2体は `~34.4秒`（`f=317`）までに `(7,4)` で撃破され、トラゴーディアは `33.7秒` から `(9,2)` の挟潮・来へ直接攻撃・神経損傷爆発を起こし、**`41.6秒`（`f=375`）までに3体全員を撃破して `(9,3)`・`(9,4)` への書字を一切許していない**（`110.4秒` まで両方とも空き赤×を確認）。
2. **飛行敵の減速仕様を高度補正込み `R²=0.9995` で定量解明（Phase 2）**: `D02`・`H01`・`D02 Wave 3` の全9トラックで、雲中墨賊・蝕の減速後速度は **`0.04977 ± 0.0016 マス/秒`（`RMSE = 0.0070 マス`）＝アークナイツ最低移動速度下限 `0.10 × 0.50 = 0.0500 マス/秒`** に一致した。さらに**隣接2石のみの非重複区間（32.65〜34.95秒、37.00〜39.15秒）でも既に `0.0500 マス/秒` に張り付いている**ことを区間回帰で証明し、単純乗算（`0.5² → 0.1625 マス/秒`）を明確に棄却した。また碁石起爆遅延は `1.25秒` ではなく **`1.35〜1.40秒`** である。
3. **魚の移動規則 `Q` に対する数理的反例を未使用30fps HD録画 `G01` から発見（Phase 3）**: `G01` の `f=7666〜7882`（`150.04〜154.34秒`）にて、`(4,2)` の潜行魚が `(3,2)`（文字なし・マゼランドローン＋凍結魚あり）を避けて `(4,3)` へ後退した4秒後、**`(4,2)` が完全に空（`Empty`）であるにもかかわらず `(4,2)` へ戻らず左の通常路 `(3,3)` へ浮上した**。`x=2` 列が全高台であるため、`(4,2)` と `(3,3)` の経路長は常に等しく（または `(4,2)` が短く）、`g275/shoal.py` (`Q`) のタイブレーク `(weight, glyph is None, order, q)` では数理的に再現不可能である。
4. **D02・water8・新予約8本（`ice` 群）の破綻が同一の `112〜120秒` 麻痺・右檻崩壊に収束（Phase 4）**: `Q` は新予約8本で **0/8 成立**（右檻不在3・水影死亡3・魚早期侵入2）。すべて `117〜120秒` に挟潮・来の麻痺数を過小評価（実戦2〜3体 vs シミュ1体）して右檻 `(6,3)` が早期破壊される同一原因から連鎖している。
5. **銀灰先行6本の `33.1秒` 早期死亡が実戦映像 `silver7.mp4` と明確に矛盾（Phase 4）**: `P`/`Q` の `base_transfer=False` はクヒツム攻撃力を約1740へ膨張させて銀灰を33.1秒に殺すが、実戦 `silver7.mp4`（`f=545〜660`）ではクロージャS2終了後も被ダメ `~737〜757` 程度で39秒以降も生存している。
6. **新7人候補 `bridge_wide.json` は「単純乗算の前提崩れ」と「マントラ `(1,1)` 移動による中盤射程喪失」の二重のリスク（Phase 5）**: マントラを `(2,1)→(1,1)` へ下げると **S3射程から中央檻 `(5,3)` が完全に外れ、通常射程からも上段青門前 `(4,0)` と `(4,2)` が失われる**。さらに `(0,2)` 配置時の自動隣接石が `tile_telout (0,1)` に乗るかも未確認であり、攻略本命として実機投入する前にオフライン修正と最小切り分けを優先すべきである。

---

## 事実・推定・不一致・仮説の区分ルール

本報告書では各記述に以下のラベルを明示する。
- **[映像直接事実]**: 実戦録画のフレーム目視および画素計測から直接確認できた事実（録画名・フレーム番号・推定時刻±誤差を併記）。
- **[データ事実]**: `jp-stage.json`・`ast_*.json`・`enemy_*.json`・操作ログ等の一次ゲームデータから確認できた事実。
- **[映像＋データ推定]**: 映像事実とゲームデータを統合して導出した定量的推定。
- **[シミュ不一致]**: 上記と Goal 2.75 シミュレータ（`C`/`C+`/`P`/`Q`）の挙動との明確な乖離。
- **[未確定仮説]**: 既存録画・一次データだけでは確定できず、Goal 3 実機実験（または最小確認）が必要な事項。

---

## Phase 1：Run 50（13人・評価値870クリア）の独立精密解析

> **独立観測データ**: [phase1_run50_events.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase1_run50_events.json) ｜ [phase1_run50_events.csv](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase1_run50_events.csv) ｜ [run50_telemetry_v2.csv](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/telemetry/run50_telemetry_v2.csv) ｜ [run50_summary_v2.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/telemetry/run50_summary_v2.json)

### 1.1 戦闘全体の時計と主要マイルストーン（`run50.mp4`, 800×450, 4fps, 全1958フレーム）
- **[映像直接事実]** 戦闘区間は `f=35`（`0.00s`）〜 `f=1903`（`311.53s ± 0.13s`）。印字ゲージ復元により全8回の押印周期（`20.0 / 60.0 / 100.0 / 140.0 / 180.2 / 220.2 / 260.2 / 300.1s`、各周期実測 `39.55〜40.35s`）と54回の撃破数遷移（うち44遷移をフレーム単位で精密確認）を抽出した（[run50_prints_1_to_8.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence/run50_prints_1_to_8.png)）。
- **[映像直接事実]** 開幕初期配置（`t=0.0s`）の文字マスは **計5箇所**：
  1. `(0,0)` = 「財」（抽出可）
  2. `(0,4)` = 「山」（抽出可）
  3. `(0,5)` = 「財」（抽出可・到達経路なし）
  4. **`(5,3)` = 「兵」**（黄黒斜線・配置不可枠。`run50 f=38` ではタイトル文字「墨染めの書閣」に隠れるが、`D02_1600x900_pixel_grid.png` および `run50_full_f1892.png` で常時存在を確認）
  5. **`(9,2)` = 「兵」**（黄黒斜線・配置不可枠。[run50_full_f0038.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence/run50_full_f0038.png)）

| 押印回 | フレーム | 推定ゲーム内時刻 | 撃破数 | DP | 残枠 | 主要盤面イベント（[映像直接事実]） |
|---:|---:|---|---:|---:|---:|---|
| 開始 | `f=38` | `0.10 ± 0.13s` | 0/57 | 10 | 5 | 初期5文字 `(0,0)財/(0,4)山/(0,5)財/(5,3)兵/(9,2)兵`。サイラッハ・イネス配置 |
| #1 | `f=247` | `20.39 ± 0.13s` | 1/57 | 6 | 0 | `(3,1)` に山生成。`(5,3)`・`(9,2)` 兵から操戈各2体出現。`(0,0)` は銀灰占有で非発動 |
| #2 | `f=465` | `60.36 ± 0.13s` | 12/57 | 6 | 0 | **`(9,3)`・`(9,4)` は空き赤×**（挟潮・来3体は37〜42秒で全滅済み）。`(0,5)` 餉事は約2.5秒で自壊 |
| #3 | `f=634` | `100.39 ± 0.13s` | 13/57 | 34 | 0 | `(9,2)` 兵は依然健在。`(9,3)/(9,4)` も依然空き赤×（`f=679` `110.43s` まで継続確認） |
| #4 | `f=876` | `140.29 ± 0.13s` | 23/57 | 23 | 0 | 中盤主力戦継続（`153.29s f=964` に `(6,0)` へ「財」を配置） |
| #5 | `f=1084` | `180.19 ± 0.13s` | 30/57 | 15 | 1 | **`(6,0)` 財が発動**（檻なし）→ 餉事出現(`181.7s`) → 青門到達(`186.5s`) → **DP+5(`15→20`)＋下赤門 `(5,5)` から追加魚出現(`~192.0s`)** |
| #6 | `f=1316` | `220.18 ± 0.13s` | 43/57 | 18 | 1 | **`(6,0)` 財が再発動**（檻なし）→ 餉事出現(`222.0s`) → 青門到達(`226.4s`) → **DP+5(`18→24`)＋下赤門から追加魚出現(`~234.9s`)** |
| #7 | `f=1560` | `260.21 ± 0.13s` | 48/57 | 43 | 2 | **`(6,0)` にトラゴーディア檻が占有 → 財は非発動**（餉事なし・DP+5なし・追加魚なし） |
| #8 | `f=1799` | `300.09 ± 0.13s` | 55/57 | 31 | 1 | **`(6,0)` にトラゴーディア檻が占有 → 財は非発動**（左下 `(0,5)` のみ発動） |
| 57/57 | `f=1892` | `310.43 ± 0.13s` | **57/57** | 7 | 0 | `(6,0)` の最終固定敵撃破で57/57到達（直前 `f=1885〜1889` の `(5,3)` 操戈撃破では56/57のまま） |
| 勝利 | `f=1896` | `311.53 ± 0.13s` | 57/57 | 8 | 0 | **盤面 `(6,3),(7,4),(7,5),(8,5)` に生存中の操戈4体を残したまま `MISSION ACCOMPLISHED`** |

### 1.2 重点調査対象3項目の独立検証結果

1. **初期配置の「兵」`(9,2)` と雲中墨賊・蝕の相互作用**:
   - **[映像直接事実]** `(9,2)` の初期「兵」は `f=38`（`0.1s`）から `f=1903`（`311.5s`）まで**戦闘中一度も消失しない**（[run50_bing_9_2_micro_f298_315.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence/run50_bing_9_2_micro_f298_315.png), [run50_bing_9_2_f325_430.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence/run50_bing_9_2_f325_430.png)）。全8回の押印で操戈を生成し続ける。
   - **[データ事実＋映像直接事実]** 雲中墨賊・蝕の経路（`routes 7, 8, 9, 17, 18, 19`）はいずれも `(9,3), (9,4), (9,5)` を経由し、**`(9,2)` には進入しない**（見た目の重なりは約0.8マス分の飛行高度オフセットによる遠近効果）。一方、Wave 3（`D02 t=111〜118s`）では挟潮・来が `(9,4)`・`(9,5)` に書き込んだ「兵」を雲中墨賊・蝕が約 `3.5〜4.0秒` の金色石板詠唱後に盗取・消去することを確認（[D02_HD_wave3_thieves_steal_bing.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence/D02_HD_wave3_thieves_steal_bing.png), [D02_HD_theft_duration_111_118s.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase2_flying/D02_HD_theft_duration_111_118s.png)）。

2. **「財」・トラゴーディアの檻・餉事・追加魚の統一規則**:
   - **[映像直接事実]** 押印処理では**味方への押印ダメージ（1000）が文字発動判定より先に解決される**。対照実験として `E05`（30fps HD）では60秒押印時に未リセットの指揮センター（HP 637）が押印ダメージで破壊されて `(0,0)`「財」が発動・餉事出現（`60.9s`）→青門到達（`69.5s`）→追加魚出現（`75.0s`）となった一方、100秒押印時は再出現済み指揮センター（HP 1637→637）が生存したため `(0,0)` 財は抑止された（[E05_HD_p2_60s_micro.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence/E05_HD_p2_60s_micro.png), [E05_HD_p3_100s_micro.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence/E05_HD_p3_100s_micro.png), [E05_HD_extra_fish_65_95s.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence/E05_HD_extra_fish_65_95s.png) vs 対照 [D02_HD_control_65_95s.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence/D02_HD_control_65_95s.png)）。
   - **[映像直接事実]** Run 50 の `(6,0)` 財は、**檻不在の押印#5（180.2s）・#6（220.2s）で2回連続発動し、トラゴーディアの紫檻が占有した押印#7（260.2s）・#8（300.1s）で2回連続非発動**となった（[run50_p5_wealth_cage_zoom.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence/run50_p5_wealth_cage_zoom.png), [run50_p6_wealth_cage_zoom.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence/run50_p6_wealth_cage_zoom.png), [run50_p7_wealth_cage_zoom.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence/run50_p7_wealth_cage_zoom.png), [run50_p8_wealth_cage_zoom.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence/run50_p8_wealth_cage_zoom.png)）。
   - **[シミュ不一致]** 同一マスの発動2回・非発動2回という強い再現性があるにもかかわらず、少人数版シミュレータ（`g275/SPEC.md`）では檻による印字抑止が依然オフのままになっている。

3. **57/57到達と勝利判定**:
   - **[映像直接事実＋データ事実]** `jp-stage.json` の固定敵総数はちょうど57体。Run 50 では `f=1892`（`310.43 ± 0.13s`）に最終固定敵が `(6,0)` で撃破されて `57/57` に到達し、`+1.10s` 後の `f=1896`（`311.53 ± 0.13s`）に**生存操戈4体を残したまま `MISSION ACCOMPLISHED`** が成立（[run50_victory_f1872_1903.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence/run50_victory_f1872_1903.png)）。追加魚残存勝利を認めた `R50-03`（T2追試）とも完全に整合する。

---

## Phase 2：飛行敵（雲中墨賊・蝕）の減速仕様の解明

> **定量データ・可視化**: [phase2_altitude_calibrated_plot.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase2_flying/phase2_altitude_calibrated_plot.png) ｜ [phase2_calibrated_results.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase2_flying/phase2_calibrated_results.json) ｜ [phase2_piecewise_windows.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase2_flying/phase2_piecewise_windows.json) ｜ [D02_stones_22_42s.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase2_flying/D02_stones_22_42s.png) ｜ [D02_wave3_stones_113_139s.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase2_flying/D02_wave3_stones_113_139s.png)

### 2.1 飛行高度パース補正と全9トラックの精密速度計測
- **[映像＋データ推定]** 飛行敵は地表よりカメラに近いため、地表ホモグラフィでそのまま距離を測ると1マスが **`M_z = 1.1467 倍`** に過大評価される（実測1マス幅：`(9.5,3.5)-(9.5,4.5)` = `108.0 px`、`(9.5,4.5)-(9.5,5.5)` = `119.0 px`、`y=4.5` 水平 = `130.05 px`）。
- **[映像直接事実]** 非減速時（`D02 Wave 3`, `110〜114s`）の通常移動速度は **`0.65 マス/秒`**（`base_ms 1.3 × moveMultiplier 0.50`）であり、基礎移速への隠れた契約減速は存在しない（[D02_HD_grid_wave3_unslowed_110_114s.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase2_flying/D02_HD_grid_wave3_unslowed_110_114s.png)）。
- **[映像＋データ推定]** 高度補正（`/ M_z`）を施した全9トラック（`D02` 3体・`H01` 3体・`D02 Wave 3` 3体）の減速後移動速度は以下の通り、**全個体が `0.0500 マス/秒` に完全収束した**：

| 録画・個体 | 盗字有無 | 測定区間（秒） | 高度補正後速度（マス/秒） | 決定係数 $R^2$ | 0.0500比 |
|---|---|---|---:|---:|---:|
| `D02` Route 8（上） | なし | 33.7〜41.8 | **0.04826** | 0.99950 | 0.965 |
| `D02` Route 7（中） | なし | 32.5〜41.8 | **0.04885** | 0.99914 | 0.977 |
| `D02` Route 9（下） | なし | 36.2〜41.8 | **0.05157** | 0.99933 | 1.031 |
| `H01` Route 8（上） | なし | 33.6〜41.0 | **0.04812** | 0.99938 | 0.962 |
| `H01` Route 7（中） | なし | 32.5〜41.0 | **0.04891** | 0.99879 | 0.978 |
| `H01` Route 9（下） | なし | 36.2〜41.0 | **0.05164** | 0.99899 | 1.033 |
| `D02` Wave 3 Route 18 | **なし** | 133〜139 | **0.04784** | >0.99 | 0.957 |
| `D02` Wave 3 Route 17 | **あり（兵）** | 133〜139 | **0.05076** | >0.99 | 1.015 |
| `D02` Wave 3 Route 19 | **あり（兵）** | 133〜139 | **0.05200** | >0.99 | 1.040 |
| **全9トラック平均** | — | — | **0.04977 ± 0.0016** | **~0.999** | **0.995** |

### 2.2 核心発見：2石非重複区間での区間速度解析による仮説の決定的分離
- **[映像直接事実]** `D02_stones_22_42s.png` より、Wave 1 の碁石ペア（2石同時）の起爆フレームは **`22.50s` (`f=1680`)、`26.62s` (`f=1890`)、`30.98s` (`f=2076`)、`35.00s` (`f=2250`)、`39.22s` (`f=2457`)** である。
- 持続時間が6.0秒（`ast_ウァン.json`: `attack@duration = 6.0`）であるため、**`32.65〜34.95秒`（2.30秒間）は第3起爆の2石のみ**、**`37.00〜39.15秒`（2.15秒間）は第4起爆の2石のみ**が有効であり、直前ペアは失効済みである。
- **[映像＋データ推定]** 区間別の線形回帰（`route7_mid`, [phase2_piecewise_windows.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase2_flying/phase2_piecewise_windows.json)）の結果：

| 対象区間（有効石数） | `D02` 実測速度（マス/秒） | `H01` 実測速度（マス/秒） | 単純乗算 `0.5^n` 予測 | 最低速度下限予測 |
|---|---:|---:|---:|---:|
| **`32.65〜34.95s`（第3起爆のみ：2石）** | **0.05056** ($R^2$=0.971) | **0.05098** ($R^2$=0.967) | **0.16250（大乖離）** | **0.05000（一致）** |
| `35.05〜36.95s`（第3＋第4重複：4石） | **0.04937** ($R^2$=0.970) | **0.04883** ($R^2$=0.976) | 0.05000 | 0.05000 |
| **`37.00〜39.15s`（第4起爆のみ：2石）** | **0.04765** ($R^2$=0.971) | **0.05139** ($R^2$=0.977) | **0.16250（大乖離）** | **0.05000（一致）** |

- **全モデルの誤差比較**（[phase2_calibrated_results.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase2_flying/phase2_calibrated_results.json)）:
  - M1 単石 `-50%` (`0.325 マス/秒`): `RMSE = 1.6557 マス`（棄却）
  - M2 2石単純乗算 `0.5²` (`0.1625 マス/秒`): `RMSE = 0.6806 マス`（**完全棄却**）
  - M3 3石単純乗算 `0.5³` (`0.0813 マス/秒`): `RMSE = 0.1931 マス`（棄却）
  - M4 基礎速度10% (`0.0650 マス/秒`): `RMSE = 0.0957 マス`（棄却）
  - **M5 エンジン最低速度下限 `0.10 × 0.50 = 0.0500 マス/秒`**: **`RMSE = 0.0070 マス`, `MaxErr = 0.0157 マス`（圧倒的一致）**

- **[映像直接事実＋シミュ不一致]** 減速は「停止・行動モーション中断・時刻同期ズレ・描画ズレ」のいずれでもなく、**実速度が連続的に `0.0500 マス/秒` の定速下限へ低下している**。また、石配置から起爆ダメージまでの遅延は `D02` 映像上で **`1.35〜1.40秒`** であり、シミュレータの `stone_delay = 1.25s` より `0.10〜0.15秒` 長い。
- **[未確定仮説]** PRTS資料（`T2-05` の `stone_rules.png`）が「乗算・無限重複」と記しているにもかかわらず **2石のみで `0.0500 マス/秒` に到達する理由** として、①石1個あたり2層付与（`0.5² × 0.5² = 0.0625 → 下限0.10`）、②実質加算（`1 - 0.5 - 0.5 = 0 → 下限0.10`）、③持続時間が6秒超、の3仮説が残る。これは **Goal 3 EXP-1（2試行・15分）** で100%一意に決着できる。なお `g275` の空中限定 `0.075` 上限（`0.075 × 0.65 = 0.04875`）は `base_ms=1.3` の雲中墨賊・蝕に対して偶然 `0.0500` を近似していたに過ぎない。

---

## Phase 3：魚の移動規則（`Q`）の独立検証

> **独立抽出＆照合データ**: [phase3_fish_independent.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase3_fish_independent.json) ｜ [phase3_crosscheck.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase3_crosscheck.json) ｜ 根拠画像: [G01_FIND02_superzoom_lifecycle.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase3_fish/G01_FIND02_superzoom_lifecycle.png) ｜ [water8_upper_micro_1944_2044.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase3_fish/water8_upper_micro_1944_2044.png)

### 3.1 独立抽出6事例と `g275/shoal.py` (`Q`)・`HUMAN_RULINGS.md` との照合

| 事例ID | 録画（使用状況） | フレーム・時刻 | 独立観測内容（[映像直接事実]） | `Q` との整合 | 判定・備考 |
|---|---|---|---|---|---|
| **F-IND-01** | `G01`（未使用30fps HD） | `f=6470〜6530` (`128〜130s`) | `(4,3)` → `(4,2)` へ空き字マス潜行継続 | 一致 | 通常の最短潜行 |
| **F-IND-02** | **`G01`（未使用30fps HD）** | **`f=7470〜7882` (`146.6〜154.3s`)** | **① `f=7666` (`150.04s`) に `(4,2)` から `(4,3)` へ後退（`(3,2)` は文字なし・マゼランドローン＋凍結魚あり）。② `f=7870` (`153.90s`) に `(4,2)` が100%空き（赤×視認）のまま `(4,3)` から左の通常路 `(3,3)` へ浮上** | **重大反例（不一致）** | **下記3.2で数理証明。個体識別ミスではない** |
| **F-IND-03** | `G01`（未使用30fps HD） | `f=7485〜7530` (`147.1〜148.6s`) | `(4,2)` に別魚字がある状態で `(4,3)` から `(3,3)` へ左浮上 | 一致 | `D02-20/21`・`W8-15/16` と完全一致 |
| **F-IND-04** | `water8`（8fps） | `f=1982〜2001` (`153.0〜155.7s`) | `(3,2)/(3,1)` 閉塞時に `(4,2)→(4,3)` へ後退 | 一致 | `Q` の後退規則と整合 |
| **F-IND-05** | `water8`（8fps） | `f=1944〜2044` (`149.5〜156.7s`) | **旧監査の自己訂正**: 3フレーム刻み精査により上段に2個体を確認。侵入魚は `f=1980〜1983` (`152.7〜155.0s`) に `(3,0)` で浮上し `f=2044` で侵入（`W8-03/05` と一致）。右から歩いた魚は孤立 `(6,0)` で潜行せず `f=2044` 時点で `(5,0)` に残存 | 一致 | `W8-03/05` を裏付け、`GEMINI_OBSERVATION.md` の混同を訂正 |
| **F-IND-06** | `run50`（4fps） | `f=670〜685` (`108〜112s`) | 下からの魚が `(5,3)` チェックポイントで折り返し（`(4,3)` 誤進入ではない） | 一致 | 経路20/21/33のチェックポイントと整合 |

### 3.2 `G01`（`F-IND-02`）が `Q` の反例である数理的証明
- **[映像直接事実]** [G01_FIND02_superzoom_lifecycle.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase3_fish/G01_FIND02_superzoom_lifecycle.png) において、`f=7470`（`146.63s`）から `(4,2)` に潜行した `Fish2` は、`f=7666〜7672`（`150.04〜150.26s`）に墨エフェクトを伴って真下の `(4,3)` へ移動し、その後 `f=7672〜7870` の全期間にわたって **`(4,2)` に完全な空き赤×が視認できる状態**のまま、`f=7870〜7882`（`153.90〜154.34s`）に左の通常路 `(3,3)` へ浮上して `(3,2)` 方向（上段青門 `(4,-1)`）へ歩き出した。他個体の割り込みはなく、個体識別ミスではない。
- **[データ事実＋シミュ不一致]** `jp-stage.json` の全魚経路は上段青門 `(4,-1)` 行きであり、`x=2` 列（`(2,1)〜(2,4)`）はすべて高台（地上通行不可）である。そのため、`(3,2)` や `(3,1)` に何があろうとも、`(4,3)` の隣接2候補 `(4,2)`（空き字マス `Empty`）と `(3,3)`（通常路 `None`）のゴール `(4,-1)` までの最小経路コストは **常に $\text{weight}(4,2) \le \text{weight}(3,3)$**（基本5歩の同点、右迂回なら `(4,2)` が厳密に短い）となる。
  ところが `g275/shoal.py` 66行目の評価キーは `(weight, glyph is None, order, q)` であるため、`Empty`（`False`）の `(4,2)` が通常路（`True`）の `(3,3)` に**必ず勝利**し、`Q` は `(4,3)→(4,2)` へ戻って無限往復するしかなく、**`(4,3)→(3,3)` への浮上を数理的に絶対に再現できない**。
- **[未確定仮説]** これを説明する候補規則は、①**直前滞在マス `(4,2)` の除外（反復回避）**、②**空き字マス優先タイブレークの不在（左 `order=0` が上 `order=3` に勝つ）**、および `f=7666` での後退原因としての ③**味方ユニット／マゼランドローンによる字マス占有ブロック** の3点であり、**Goal 3 EXP-3（2試行・20分）** で完全に切り分け可能である。

---

## Phase 4：実戦とシミュレーションの同期比較

> **同期比較画像＆乖離一覧**: [phase4_divergences.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase4_divergences.json) ｜ [run50_20_36s_caoge_trace.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase4_sync/run50_20_36s_caoge_trace.png) ｜ [run50_right_lane_zoom_20_110s.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase4_sync/run50_right_lane_zoom_20_110s.png) ｜ [sync_D02_video_vs_Q.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase4_sync/sync_D02_video_vs_Q.png) ｜ [sync_water8_video_vs_Q.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase4_sync/sync_water8_video_vs_Q.png) ｜ [silver7_silverash_28_38s.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase4_sync/silver7_silverash_28_38s.png)

### 4.1 必須7調査項目の最初の乖離原因まとめ

| # | 調査項目 | 最初の乖離時刻 | 実戦映像の事実（[映像直接事実]） | シミュレータの挙動（[シミュ不一致]） | 根本原因の分類 |
|---:|---|---|---|---|---|
| 1 | **Run 50 の最初の乖離（0/384全敗）** | **`33.7〜38.0秒`** (`run50 f=314〜329`) | 初期 `(9,2)` 兵由来の操戈2体は `(7,4)` で **`~34.4s`** (`f=317`, `3498`ダメ) までに処理。トラゴーディア `(8,2)` は `33.67s` から `(9,2)` の挟潮・来 `#7` を攻撃し `34.39s`/`35.44s` に爆発→**`41.55s` (`f=375`) までに `#7,#9,#11` 全滅、`(9,3)/(9,4)` は無書字（空き赤×）** | `C+`/`Q` では操戈 `#60,#61` が `36.9s/38.5s` に `(7,3)/(7,2)` へ到達し**トラゴーディアの照準を奪取**。挟潮 `#7` が `38.0s` に `(9,3)`、`#9` が `48.0s` に `(9,4)` へ「兵」を書き、60/100秒押印の操戈が4→8体へ倍増し **`110.5s` に操戈2体が侵入して全384本敗北** | **操戈の経路速度／マントラS3 `(7,4)` 射程処理＋トラゴーディア照準優先度** |
| 2 | **飛行敵の移動と撃破タイミング** | `22.5〜41.0秒` (`D02`/`H01`) | 2石単独区間でも `0.0500 マス/秒` の定速下限。起爆遅延は `1.35〜1.40s` | `B`（単純乗算）は `0.1625 マス/秒` で全開発試行崩壊。`C/C+/P/Q` は未検証の空中 `0.075` 上限＋`1.25s` 遅延で近似 | **碁石減速層数/重複式＋起爆遅延0.10〜0.15s過小** |
| 3 | **`water8`・`D02` の魚侵入時刻** | `116.5〜119.7秒` | `D02`: `119.68s` 右檻 `(6,3)` に5体捕捉（魚含む・BLK6）、`133.01s` `(3,1)` 空き、`169.37s` 侵入。`water8`: `119.6s` 挟潮3体麻痺、`122.05s` 水影生存・右檻魚保持、`156.72s` 浮上魚侵入 | `Q` は挟潮麻痺を1体しか再現せず右檻が `117.3s`/`119.7s` に早期消滅。`D02` は `#19` が `116.5s` に逃亡潜行し **`157.5s` 侵入（-11.9s）**。`water8` は `119.98s` 水影死亡→`122.33s INVALID`→`125.5s` トラゴ/クロージャ死亡→**`134.0s` 侵入（-22.7s）** | **112〜120秒の挟潮麻痺付与数・攻撃中断・右檻生存の連鎖破綻** |
| 4 | **銀灰先行戦略の早期死亡** | **`29.1〜33.1秒`** (`silver7 f=545〜660`) | `silver7` で銀灰 `(3,0)` はクロージャS2中ほぼ無傷、終了後（`f=620`）も被ダメ **`~737〜757`** に留まり、青バリア/回復込みで **39秒（`f=660`）以降も生存** | `P`/`Q` が操戈強化を `base_transfer=False`（契約後攻撃力参照）にしたことでクヒツム攻撃力が約1740へ膨張し、**長尺6本すべてで銀灰が `33.1s` 死亡 → `67.51s INVALID (absent)`** | **操戈バフ参照（`base_transfer=False` の誤採用）＋銀灰耐久・回復不足** |
| 5 | **新予約8試行（`ice` 群）の不成立原因** | **`116.12〜120.54秒`** (6/8本), `133.3秒` (2/8本) | 実機では全8本とも五枠水影系列で120秒以降へ進行 | `Q` は **0/8 成立**：`119.55〜119.66s` 右檻 `(6,3)` 不在×3、`116.12〜120.54s` 水影不在（`no free clone`）×3、`133.3s` 魚 `#19` 早期侵入×2 | **項目3と完全同一（112〜120秒の麻痺・右檻・水影死亡クラスタ）** |
| 6 | **オペレーターの攻撃対象の違い** | Run 50 `34〜38s`、D02 `112〜120s` | Run 50 ではトラゴーディアが `(9,2)/(9,3)` の挟潮を優先撃破。D02 では挟潮3体中2体以上が麻痺 | Run 50 `C+` では `(7,3)/(7,2)` の操戈がトラゴーディアの照準を奪取。D02/water8 ではマントラ・トラゴーディアの麻痺/神経損傷配分が実戦と乖離 | **照準優先度（残経路長計算・操戈移動速度・麻痺付与漏れ）** |
| 7 | **撃破数一致なのに盤面が異なる事例** | **`D02 117.3s & 119.66s`（ともに15撃破）**、Run 50 `105.8s`（ともに13撃破） | `sync_D02_video_vs_Q.png` 上段2枚：**実戦も `Q` も同じ `Kills = 15`** だが、実戦は魚が右檻 `(6,3)` に捕捉され `(4,3)` は空。`Q` は右檻崩壊済みで `F#19*` が `(4,3)` に潜行逃亡済み | Run 50 `C+` でも `105.8s` に実戦と同じ13撃破に並ぶが、実戦は `(9,3)/(9,4)` 空きなのに対し `C+` は操戈2体が青門直前に迫っており4.7秒後に敗北 | **撃破数MAEは内部状態（拘束・潜行・書字）の破綻を隠蔽する指標限界** |

> **重要な示唆（項目7）**: 開発評価で撃破MAEが `0.15〜0.33` と小さく見えても、`D02 119.66秒`（両方15撃破）の同期比較画像が示す通り、**撃破数が完全一致している瞬間に「魚が檻にいるか逃亡潜行したか」「右に兵が書かれたか」が真逆になっている**。今後の回帰評価には「撃破MAE」だけでなく、**チェックポイント盤面状態（右檻捕捉数・`(3,1)/(9,3)/(9,4)` 文字占有・水影生存・銀灰39秒生存）**を必須指標に加えるべきである。

---

## Phase 5：新しい7人攻略候補（`bridge_wide.json`）の戦術評価

> **射程・盤面比較図**: [phase5_wang_mantra_swap_diagram.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase5_tactics/phase5_wang_mantra_swap_diagram.png)

### 5.1 過去録画との照合
- **[データ事実]** `tmp/cc/film/*/plan.json` 全38計画を全数検索した結果、ウァンを `(2,1)`・マントラを `(1,1)` に交換した配置や、左端 `x=0` 列へ碁石を配置した実戦録画は**1本も存在しない**（全録画がウァン `(1,1)`・マントラ `(2,1)`、例外は `B01` のマントラ `(2,2)` のみ）。したがって本案の挙動はすべて未実測であり、実測済みと断定できない。

### 5.2 6項目による技術的・戦術的評価

1. **左端 `(0,2)` の碁石による迎撃は物理的に可能か？（未検証リスク大）**:
   - **[データ事実]** `jp-stage.json` 上で `(0,2)` は `tileKey = tile_fence_bound, heightType = LOWLAND, buildableType = MELEE, passableMask = FLY_ONLY` であり、メレー配置可のため手動配置自体は仕様上可能と推定される。
   - **[シミュ不一致リスク・未確定仮説]** 問題は `g275/battle.py` L554–572 の**自動隣接石の配置先**である。シミュレータは隣接候補 `[(0,1), (1,2), (0,3)]` のうち `buildableType == "NONE"` の **`(0,1)`（`tile_telout`）** を最優先に選んで縦ライン（`(0,0)〜(0,5)`）を起動する。しかし実機アークナイツで **`tile_telout` にウァン素質1の自動石が配置可能かは未確認** である。仮に `(0,1)` が配置拒否され、かつ右隣高台 `(1,2)` が `(0,3)` より先に選ばれた場合、**横ライン（`(0,2)〜(3,2)`）が起動して左端縦経路の飛行敵を100%撃ち漏らす**。また起爆遅延が実測 `1.35〜1.40s`（シミュ `1.25s`）である分、飛行敵が `+0.07〜0.10マス` 余計に進む。
2. **実際の飛行敵の移動経路と整合するか？**:
   - **[データ事実]** `routes 7, 8, 9` は右端離脱後に `(0,1)` へ転移し `(0,5)→(1,5)→(1,0)→(2,0)` へ進むため、縦ライン起動が成立すれば経路自体は整合する。
   - **[映像直接事実による前提の再評価]** そもそも本案が考案された理由は「単純乗算（`paired_slow=1`）だと右端6投で撃ち漏らして43.4秒にウァンが死ぬ」という懸念であった（`g275/search/REPORT.md` L7）。しかし **Phase 2 の実戦計測で2石単独区間でも `0.0500 マス/秒` に張り付くことが証明済み** であり、`D02`/`H01` の標準右端6投では撃ち漏らし自体が発生していない。
3. **攻撃対象の選択は正しいか？**:
   - **[データ事実]** ウァンを `(2,1)` 右向きに置くと攻撃範囲（`3-3`）が `x=2..5, y=0..2` へ1列右に広がり、`(5,0)`・`(5,2)` をカバーできる利点がある反面、最前線に1マス近づくため中盤の挟潮・来／旺財の照準距離・配置順（最後配置ヘイト）管理がシビアになる。
4. **シミュレータが過大評価している能力はないか？**:
   - あり。①`stone_delay = 1.25s`（実測 `1.35〜1.40s`）、②`(0,1)` `tile_telout` への確実な自動石配置、③`(0,2)` への飛行敵重複時の手動配置可否（`battle.py L544` は飛行敵を占有除外している）、④`bridge_wide` 自体がシミュレータ上でも **全条件0勝（中央値 `150.3〜156.0秒` で魚侵入敗北）** であり、既に実機で達成済みの `D02`（`169.37秒`）すら下回っている。
5. **他の経路の防衛能力が低下していないか？（重大な戦術的欠点）**:
   - **[データ事実]** [phase5_wang_mantra_swap_diagram.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase5_tactics/phase5_wang_mantra_swap_diagram.png) の通り、マントラを `(2,1)→(1,1)` へ1列下げると：
     - **S3射程（`3-17`）から中央檻の主戦場 `(5,3)` と上段 `(5,0)` が完全に脱落する**（`dx=4` で射程外）。
     - **通常射程（`3-1`）から上段青門直前 `(4,0)` と中央魚マス `(4,2)` が完全に脱落する**。
     - 結果として、7人攻略の真の難所である **中盤（110〜165秒）の魚・抜山・挟潮に対する火力と麻痺供給が明確に低下する**。
6. **実際に検証する価値があるか？（総合結論）**:
   - **「クリアを目指す本命攻略案」として通し検証する価値は低い**（前提の単純乗算が実測と反し、中盤火力を犠牲にしており、シミュ上でもD02に劣る0勝案のため）。
   - **「`(0,2)` の自動石配置先（`tile_telout` 挙動）と左端迎撃の物理成立性を確認する47秒限定の1回切り分け実験（Goal 3 EXP-4）」としてのみ限定的な価値がある**。

---

## Phase 6：最小限の実機実験設計（要約）

全詳細（編成・配置・方向・操作時刻・観測対象・仮説別予測・判定基準・所要時間）は **[GEMINI_GOAL3_EXPERIMENTS.md](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/GEMINI_GOAL3_EXPERIMENTS.md)** にまとめた。オフライン修正（判断 **D**）の完了後、以下の上位5件（合計8試行・約90分）を順に実施する：

1. **EXP-1（最優先・2試行・15分）**: ウァンS2碁石「1石単独 vs 2石同時」の飛行敵・地上敵の減速速度および回復時刻（6s vs 8s）計測 → 2石で `0.0500 マス/秒` に達する物理機構（1石2層 vs 加算 vs 持続時間）を一意特定。
2. **EXP-2（最優先・870攻略併用・2試行・25分）**: 標準7人（ウァン `(1,1)`・マントラ `(2,1)` 維持）の `D02` 改良版を60fps録画し、`112〜125秒` の挟潮麻痺付与元・右檻HP推移を精査しつつ `169.37秒` 超えを同時検証。
3. **EXP-3（高優先・2試行・20分）**: 評価値0のクリーン盤面で魚1体を使い、`G01` 反例の3仮説（直前マス除外 vs 左優先タイブレーク vs マゼランドローン占有ブロック）を完全分離。
4. **EXP-4（中〜高優先・1試行・15分）**: `bridge_wide` 序盤47秒のみ（あえて右端石を1投減らして1体転移させ）、`(0,2)` 配置時の自動石座標（`(0,1)` か `(0,3)` か `(1,2)` か）と左端迎撃可否を1回で白黒判定。
5. **EXP-5（中優先・1試行・15分）**: `silver7` 序盤40秒を60fps高解像度で再計測し、クヒツムの正確な赤ダメージ数値から操戈バフ参照（`base_transfer`）と銀灰生存余裕を確定。

---

## 人間への確認質問候補（原則不要・どうしても必要な場合のみの任意2件）

既存録画から主要原因を特定できたため追加質問は必須ではないが、実機実験（EXP-1・EXP-4）を省略できる可能性がある**実機知識ベースの確認事項**を最大2件だけ挙げておく（回答不要ならEXP-1・EXP-4で自動確定する）。

1. **ウァンS2の碁石1個（相方を撤去した起動済み1石）だけを敵に当てた場合、減速は `-50%` 1層分（0.5倍）ですか、それとも1石で複数回（あるいは加算で）減速が入りますか？**（`D02`/`H01` では2石ペア単独区間でも下限 `0.05 マス/秒` に張り付いているため）
2. **ウァン素質1の「配置不可マス優先の自動碁石配置」は、転送出口マス（`tile_telout`：左上の `(0,1)`）にも自動配置されますか？**（`bridge_wide` の45.30秒 `(0,2)` 待ち伏せが縦起動するか横起動するかの分岐点）

---

## 監査で生成・保存した全成果物インデックス

- **最終報告書・実験計画書**:
  - [GEMINI_REVIEW_GOAL275.md](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/GEMINI_REVIEW_GOAL275.md)（本報告書）
  - [GEMINI_GOAL3_EXPERIMENTS.md](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/GEMINI_GOAL3_EXPERIMENTS.md)（Phase 6 上位5実験計画）
- **Phase 1（Run 50 独立観測）**:
  - [phase1_run50_events.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase1_run50_events.json) / [phase1_run50_events.csv](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase1_run50_events.csv)
  - 根拠画像55枚: [gemini_review_g275_out/run50_evidence/](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/run50_evidence)
- **Phase 2（飛行敵減速解析）**:
  - [phase2_altitude_calibrated_plot.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase2_flying/phase2_altitude_calibrated_plot.png) / [phase2_calibrated_results.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase2_flying/phase2_calibrated_results.json) / [phase2_piecewise_windows.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase2_flying/phase2_piecewise_windows.json)
  - 根拠画像・追跡検証: [gemini_review_g275_out/phase2_flying/](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase2_flying)
- **Phase 3（魚の移動規則独立検証）**:
  - [phase3_fish_independent.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase3_fish_independent.json) / [phase3_crosscheck.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase3_crosscheck.json)
  - `G01` 反例・`water8` 検証画像: [gemini_review_g275_out/phase3_fish/](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase3_fish)
- **Phase 4・5（同期比較＆新7人案評価）**:
  - [phase4_divergences.json](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase4_divergences.json) / [gemini_review_g275_out/phase4_sync/](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase4_sync) / [phase5_wang_mantra_swap_diagram.png](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/phase5_tactics/phase5_wang_mantra_swap_diagram.png)
- **再利用テレメトリ＆解析スクリプト（新規コピー上）**:
  - [gemini_review_g275_out/telemetry/](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/telemetry) / [gemini_review_g275_out/scripts/](file:///g:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab/experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/scripts)
