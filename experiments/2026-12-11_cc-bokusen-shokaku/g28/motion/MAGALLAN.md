# マゼランの入場と通常攻撃　2026-12-16

対象は固定編成のマゼラン本体、S1装備。direct-wang-entry を比較元に、direct-mag-attack は発射前隙のみ、direct-mag-entry は前隙と入場待ちを変更。無敵は今回変更していない。既定動作は維持。Goal未達。

## 前隙を独立に検証

提供APK charpack/char_248_mgllan の Attack は _waitForAttackEvent=1、_animKey=Attack、_preDelay=0、_maxAnimScale=1。MUMU.md の追加データから ally_timing.py が前後Spineとベイク済み OnAttack の一致を確認した。Attack は全長33F、発射19F。Skill の15Fと区別する。通常周期48Fなので等速、33F未満の周期では比例短縮する仮説。マゼランの Start は全長30F、OnStart は5F。初弾は入場と前隙を合わせ49Fを想定。弾速10の既存追尾を維持し、飛行時間を別計算した。

magallan_marks.py は実機1600×900の同じ配置・向きで頭付近の白い発光を抽出。発光時点を起点に magallan_pose.py で27枚前の頭とリュックの位置を画像相関で追跡し、直前3枚が静止した後の左移動の始点を測った。予測時刻を参照しない。A04 の初弾は一時停止直前で直後画像が不足するため、全録画共通で前または後の隣接画像に輝度上昇がある条件にした。検出器はG3A05、A05、G01等の画像も参照しており、既存holdout区分は完全な盲検ではない。検証用の範囲と座標は戦闘計算から分離。

13録画35発中、連続画像と姿勢を確認できた30発は19Fが25発、20Fが5発。G3の初弾4発とA05初弾1発は測定不可。30fps録画のコマ数であり、ゲーム内部の時刻と表示の相対差は未確定。目安は±1〜2F。前隙自体の絶対誤差中央値/P90は12F仮説で7/8F、19Fで0/1F。配置からの待ち時間と独立に19Fを支持する。

## 発射時刻と発数

mag から stamp60 直前まで初弾から順番に対応。GUI時計で観測された最後の画像までの予測数と検出数の一致は0/13から12/13。G3A05は境界で1発過剰。全35発の予測発射時刻と発光の絶対誤差（中央値/P90、F）は以下の通り。

|条件|GUI時計|配置からの経過時間|
|---|---:|---:|
|従来|43.00/45.92|34.92/36.44|
|19Fのみ|36.00/38.92|27.92/29.44|
|入場30Fと19F|6.00/8.99|1.72/4.42|
|同上、既存holdout 9発|5.78/8.01|1.41/4.34|

後者は録画側の to59.gauge_s を配置時の原点とした感度分析。実機で配置操作から動き出すまでの時刻は特定できていない。チャート、GUI、予測には時計の補正を入れていない。G3A05の既存混合9標本では発射1.99/5.59→2.34/10.61F、着弾3.34/5.99→4.40/11.61F。最寄りの予測弾との照合は発数差で別の弾を拾うため、初弾から数える検証と分けて評価する。

## 回帰の経路

38本の成立25本、共通1626点の撃破数とDP絶対誤差合計157と571は不変。全1946点の診断値では撃破数MAE 0.15365→0.15622。seven23 で第8撃破の実測68.003秒に対し68.7→68.9秒。68.367秒の敵#12の残HPは両者11.09。旧版は68.7秒のマゼランで倒れ、68.733秒にイネスの発射が失敗し即再攻撃。新版はマゼランが68.333秒に既に命中しており、イネスが68.733秒に発射成功。次の攻撃開始は69.267秒に変わる。敵#13の初撃拘束が73.067→72.7秒、87.967秒の縦位置が1.417→1.365となり、敵#15への初撃拘束は88.5→91.967秒。第10撃破は96.4→99.367秒（観測96.2）。連鎖を示すシミュレーション内の値であり、実機の攻撃対象は未確定。次は第8撃破より前の残HP差と発数を優先する。

G3A05 117.99秒まで描画と詳細ログなし6回中央値0.373→0.375秒。テスト144+9+5成功。GUIは模擬DOMで時刻を移動。実ブラウザ外観未確認。

## 再現

実験ディレクトリで既存録画と依存関係を使用。replay.py は --mag-entry-motion または --mag-attack-motion。

~~~powershell
python g28/motion/magallan_marks.py mag-check.json
python g28/motion/magallan_pose.py mag-check.json mag-pose-check.json
python g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-mag-entry
python g28/motion/benchmark.py direct-mag-entry mag-entry-benchmark.json
python g28/motion/prefix.py direct-mag-entry mag-entry-prefix.json
python g28/motion/selection_audit.py mag-entry-audit.json direct-mag-entry direct-mag-attack
python -m unittest discover -s g28/motion
python g28/test_revision.py
python g28/test_fish_return.py
~~~

