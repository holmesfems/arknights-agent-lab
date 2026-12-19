# 水影の入場・標的確定と実機HPバー

2026-12-16。FISH_HEAL.mdの続き。比較用モードのみ。既定と既存の評価ラベルは維持。Goal未達。

## データと試験条件

提供APKのbtl_pfb_tokens_0.内token_10030_mlyss_wtrman.skel。Start・A_Start・B_Startは30F、StartにOnStartなし。Change_A/Bは20F。Attack、A/BのAttackとCombatは長さ24F、OnAttackは9Fでベイクと一致。別クリップB_Attack_2はベイクに9/10Fの2回があり、発動条件が分からないため通常攻撃に混ぜていない。projectile_chr_mlyss_wtrman_logicの_speedは4。速度単位は従来のマス/秒仮説。版26-11-20-07-13-06-54636737。数値のみ保存。

- direct-water-motion はdirect-tile-healに水影本体のStart中の攻撃待機を追加。近接も9F後に発生。遠距離は発生後に飛行。24Fより短い周期でのみ短縮。分身の入場制限は未適用。
- direct-water-entry はさらにStart中の被ダメージを防ぐ。標的選択は可能。direct-water-change はさらにコピー時に変身20Fの攻撃待機を加える。変身中の無敵は仮定しない。CopyでStartを解除。
- direct-water-expose はwater-entryに入場中の遠距離の新規照準禁止を追加。ブロック対象は維持。local-waterとlocal-exposeはそれぞれ同じ条件をfish-healに適用。各入場制限、コピーによる解除と短縮規則は仮説。8Fの魚待機と檻回復も未確定。

## 録画の再採点

tmp/cc/water5、6、7、9、10.mp4。既存iceチャートの記録と更新時刻差0.05〜0.14秒、配置と操作内容を照合。録画8fps。操作記録の2時刻間で通常再生区間を等分。800×450原寸の水影HPバー中央44pxで青成分145超かつ赤との差35超の幅が12px未満の状態が2コマ続く先頭を消失候補とした。HPの厳密値や撃破自体の証明には使えない。1録画コマ約3.75F、操作時計と描画の誤差もある。映像番号、座標、時刻は評価専用。

|録画|評価区間 秒|バーの観測|water-expose 予測|
|---|---|---|---|
|water5|114.80〜116.13|全11コマで残存、後の1566コマで変身姿|残存|
|water6|114.79〜116.12|1539まで残存、1540から消失、推定115.636秒|115.567秒退場、約2.1F早い|
|water7|113.75〜117.88|全33コマで残存|115.567秒退場、矛盾|
|water9|118.94〜120.54|全13コマで残存|残存|
|water10|118.93〜120.53|全13コマで残存|残存|

water6は1579コマでマゼランの選択画面が残り、次の操作も失敗。操作ログのcopy_magにエラーがないことだけでは変身成功を保証できない。water-entryは水影が生きてコピーできると予測。water-exposeでは114.733秒に照準、115.40秒に2発、115.567秒に退場。無敵だけで3発を防ぐモデルと区別できる。water7では同じ予測が外れた。配置前の78〜89秒に3操作が0.06秒異なるほか、water6は114.79秒にコピー選択、water7は選択なし。実機で挟潮・来が麻痺またはブロックされる時刻、コピー選択中の状態が次の検証対象。水影が消えた場合の休眠・復帰は未解決。

water5ではtileで114.433秒に挟潮・来が爆発し発射中断。tile-healでは同時刻に発射、114.667秒に水影が倒れ114.833秒に爆発。water-entryは被弾を無効化、water-exposeは照準が遅れて発射に至らない。水影の生存だけではこれらを識別できない。

## 38件の固定入力

1,946点には操作不成立や終了後も含む。成立数は従来のtrial.valid。water6を含むので実機との一致数と区別する。

|direct- 以下|成立|撃破数MAE|DP MAE|配置枠一致|水影の区間末の在否一致 /5|
|---|---:|---:|---:|---:|---:|
|tile|25|0.13720|0.51131|1889|4|
|tile-heal / water-motion|26|0.13875|0.50771|1897|3|
|water-entry / water-change|28|0.13823|0.51696|1897|4|
|water-expose|27|0.13772|0.51696|1897|4|
|fish-heal|18|0.16650|0.71326|1837|3|
|local-water|20|0.16290|0.71326|1856|4|
|local-expose|19|0.17318|0.77852|1829|4|

共通成立1,606点でtile→water-exposeの絶対誤差合計は撃破122→124、DP554→554、枠42→40。反復使用済みholdout 186点は撃破11→12。未知操作の改善は未証明。ice_c8bcの116秒まで、trace_motion無効、30Hz、初回除外4回の実行時間中央値はtile 353ms、tile-heal 351ms、water-entry 354ms、water-expose 358ms。小標本で探索性能の保証にはならない。

silver_356bの早期漏れは別問題。fish-waitとfish-healで119.23秒のトラゴーディアの標的が右の魚から左の魚へ変化。次の魚への初損傷が122.63→135.50秒になり防衛地点での爆発と拘束が消える。予測漏れは150.53→138.47秒。対応候補はsilver9.mp4。どの檻が実際に更新されたかは未確定。

## 再現

実験ディレクトリで既存のUnityPy、OpenCVとNodeの@pixi-spine/runtime-3.8を使用。必要に応じNODE_PATHを既存node_modulesに設定。出力は作業用ディレクトリへ。water_panelは指定した録画区間だけをHTMLに埋め込む。実行例はwater6。画面外の時刻は録画なし。旧GUIの1倍速録画も維持。

~~~powershell
$env:PYTHONPATH="g28/ranged"
python g28/motion/baked_events.py baked.json
python g28/motion/water_timing.py baked.json timing.json
python g28/motion/water_window.py windows.json direct-tile direct-tile-heal direct-water-motion direct-water-entry direct-water-change direct-water-expose direct-fish-heal direct-local-water direct-local-expose
python g28/motion/water_panel.py 6 direct-water-expose water6.html
python g28/motion/benchmark.py direct-water-expose bench.json
python g28/motion/prefix.py direct-water-expose prefix.json
python -m unittest discover -s g28/motion
python g28/test_revision.py
python g28/test_fish_return.py
~~~

テスト210+9+5成功。water_windowは再実行し同一JSON。GUIはNode模擬DOMで3ファイルのボタンと全55コマの時刻・画像対応を確認。実ブラウザでの外観は未確認。
