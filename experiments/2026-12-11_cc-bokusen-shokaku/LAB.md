# 墨染めの書閣 870　オフライン分析

[23/57の検証と追加API](LAB_REPLAY.md) / [既存資産](LAB_SOURCES.md) / [実戦検証](LAB_RESULTS.md) / [158秒の予測図](board.svg)

2026-12-13 JST。目的は実戦で検証する仮説を絞ること。基準は同時配置5人の ice-s3line。旧 run.json の57撃破と、編成上限7人の seven は別の実験。初期DP12はテキサス込み。端末や通信は不要。Python 3.14で検証。以下はこのディレクトリで実行。

~~~powershell
python -X utf8 lab.py state mid-run --time 158 --ids 31 34 --svg board.svg
python -X utf8 lab.py probe mid-run --time 158 --name イネス --slot 3 --pos 5 0 --facing right
python -X utf8 lab.py suspects --start 162 --time 165
python -X utf8 lab.py compare mid-run right --start 152 --time 163.55 --ids 34
python -X utf8 lab_validate.py
python -X utf8 lab.py compare ice left up --start 102 --time 117.88 --routes 20 22
python -X utf8 lab.py rank ice --name マントラ --slot 3 --start 147 --time 155 --routes 20 22
python -X utf8 lab.py spawns --routes 17 18 19
python -X utf8 lab.py route --routes 24
python -X utf8 lab.py stamps --time 140
python -X utf8 lab.py ledger example.json --time 150
python -X utf8 -m unittest discover
~~~

他に map / roster / rules / enemy。標準出力はJSON。経路は0始まり、個体IDは出現時刻・経路順で固定。座標は左上の財が (0,0)、右と下が正、上ゴール (4,-1)。戦闘秒は停止や選択スローを除く。固定出現は1ウェーブ57体、契約の隠しグループ込み。追加の魚は別枠。各経路の steps は生の指示を座標変換したもの。path は [開始秒,終了秒,始点,終点]、消失中は空白。端点は終了秒を含まない。

## 判断に使える範囲

* mid-run は実機の中央案を停止直前までと再開後で連結。left-run は左案の実測。right-run は右向き追試の実測。swim --ids 30 は下側出現の魚について (5,3) 使用中と、さらに (3,1) 使用中の2仮説を比較する。泳ぎは1マス4秒、初回浮上までで終了。通常のstateには混ぜない。right は中央案のイネス再配置を右向きにした比較用。suspects は指定区間の無妨害退出候補、probe は資金を使わず候補位置の射程と地上敵を照会する。--ids で対象を絞っても ground_ids は全地上敵を調べる。block_candidates は必要ブロック数を満たす同マスの近距離候補。既にブロック中の数を引いていない。
* state の attackers は射程候補。range_priority は敵の基本半径内で配置の新しい順、旺財は銅貨を保持している想定。ブロック、挑発、特殊優先、ステルス、無敵、対空可否は未適用。focus の3列目は重なる射程数。Lancet-2 は回復候補専用。マントラS3の allies は麻痺誘発の候補で、スキル発動回数も別途必要。
* compare は実際の配置・撤退・スキルの境界で区間を分割。seconds は射程内の延べ敵秒、union は1人以上、overlap は2人以上が届く延べ敵秒。hot は重複時間の長いマス。rank は開始時点の味方を固定して指定スキルの全時間有効を仮定する配置探索。0で通常射程。順位は火力や勝率を表さない。
* ice は過去の試行 2cd64e220c77cdd3/1797076688023632700.json の冒頭149.54秒。left はマントラを (1,2) 右、up は (2,2) 上に変えた反実仮想。双方とも元ログの時刻とDPを固定する。実機の左案ログは lab_left_trace.json。端末ログの cost を上書きする anchored モードのDP一致は検証に含めない。trace_end 以後の状態は最終配置を維持した外挿。
* マップと出現指示はJP JSON由来。地上は既存 Board.route の4近傍最短路、飛行は直線、待機中は移動停止、転送中は対象外。移動係数0.5。半マス境界で滞在時間を積分する。敵の旋回・個体差・通常ブロック・死亡・攻撃停止・文字回収・山生成による経路更新は未適用。退出時刻は無妨害の目安。毎回生きている実敵の一覧ではない。stamps は20秒から40秒ごとに仮の抜山位置と字枠連結を判定する独立スナップショット。前回の印字による召喚・破壊・ダメージは伝播しない。
* enemy.base はステージ上書き後、local は契約個別補正、estimate は同種%加算後に固定値を足した仮値。全体補正は rules。元資料は tmp/cc/risk1〜5.jpg、今回の同時配置5人画面と seven.md。契約の全項目を実機で個別に再測定していない。禁止6マスは旧記録とE00・A04の初期盤面で確認。中央 (5,3) は橙の斜線枠と兵の初期文字を反映。rank は他の占有物を自動判定しない。
* roster はスズランを含む13名の参照データ。ウァンは潜在6、ほかは潜在1の参照値。編成画面のレベルを使い、スキルは特化3相当を基本にした。実際の潜在、モジュール差、全スキルの特化状況は未確定。skills の各行は持続秒、右向き範囲、初期SP、必要SP。範囲は記号◎が原点。コストは ice の実測を優先。特化・コスト交換・初期SPを自動推定しない。

## 入力と再現

任意のJSONパスを ice の代わりに渡せる。example.json は操作の書式例。contract は five または seven。seven は初期10、同時9、異なる配置者7人まで。両方ともクロージャX3の下限−5を仮定。dp と start は指定時点の資金と時刻、phase は自然回復の位相0〜799。非負は4秒、負は8秒で1回復。通常費用で−5を割る配置は不成立、さらに残り正額から最大10消費。events は時刻昇順、同時刻は配列順。最初の不成立で予算計算を止める。errors があれば以後の比較値を採用しない。

* deploy に name,pos,facing,cost。再配置費用は明示する。初回省略時は潜在参照値と職分倍率のみ。retreat の refund は省略時半額切捨て、cooldown は省略時基礎再配置×1.75。撃破回収・素質・支援・コスト交換・控えの効果は cost / refund / income で指定。device は追加消費込み。skill の slot は1始まり、発動成功を仮定。SPは sp と state で確認できる。操作遅延は含まない。

### SPと育成条件

* JSONの contract と profile を両方 seven にすると lab_team.SEVEN の実測編成7人を使用。初回コスト、イネスとバグパイプの再配置費、イネス初回撤退後35秒、バグパイプの今回費用返還、編成中の先鋒初期SP+8を反映。プロフィールなしでは参照値。支援はウァン潜在6 S2、他の装備と育成確認範囲は [記録](SEVEN_FILM.md) 参照。プロフィールは全所持一覧ではない。
* loadout は名前からスキル番号の辞書。省略時は手動発動イベントから推定。自然回復は秒1、スズラン配置中は補助に+0.4、持続中は蓄積停止。support_bonus と vanguard_sp、個別の deploy.initial_sp は上書き可能。ready_if_unchanged は今の速度が続くなら最短で使える時刻（既に満タンなら照会時刻）。攻撃回復は sp イベントで amount を入力。自動発動は初回の目安のみ、パッシブはSP対象外。strict_sp を true にすると条件付き計算で不足時に配置台帳を停止。既定の記録再生では不足も casts に残して実測時刻で続行。仮定を変えた後は errors と casts を先に確認する。
* controls は対象ID、開始、終了、速度係数。重複時は最小値。ウァンS2特化3は命中から6秒間0.5。配置時刻を命中時刻にしない。cages は神経損傷爆発を観測した時刻 t、生成位置 pos、S3終了時刻 skill_end、被弾列 hits を入力。生成時の同マス地上候補を捕捉し、3被弾・手動撤退 remove・終了+30秒の最短まで移動を止める。exclude で対象外IDを除く。既存待機の時計は進む。再召喚による古い檻の解除は remove で明示。耐性判定・文字状態・被弾自体は予測しない。
* courier_exits に餉事の到達秒を列挙。+5と同時に経路20相当の魚を追加。walls と reserved はそれぞれ静的な通行禁止・配置予約。glyphs は t,pos,value の変更列。survivors は印字秒文字列ごとの生存する阻止者の座標列。泳ぎを含む個別検討は seven_stage.Board.fish_window / fortune_race、手動・自動の石は stone_clear / stone_targets を使う。
* lab_ice.py left ../../tmp/cc/left.json は play.py 用台本を書き出すだけ。ice / mid / right も指定可。mid と right は153秒台の石を (6,1) に変更して158秒以降に350msの観測を18回追加。支援ウァンS2 X3、イネスS3、凛御シルバーアッシュ先発を前提。交換後12札の検査を追加。既存の台本は変更しない。lab.py import left --log ../../tmp/cc/lab-left2/last_run.json は対応する冒頭ログを変換。分割ログは --offset で補正し前区間の events を先に結合する。同期後の絶対時刻に二重加算しない。座標対応はこの台本系統のみ。
* lab_data.json は prepare_lab.py がJPステージ、enemy_*.json と AstesiaBot の p1_名前.json、p6_ウァン.json から抽出した数値と幾何のスナップショット。読み込みにキャッシュ不要。再生成は tmp/cc に元データがある場合のみ。元ステージのSHA256は同ファイル内。seven_stage.py の従来テストは元データがないと一部スキップされる。
