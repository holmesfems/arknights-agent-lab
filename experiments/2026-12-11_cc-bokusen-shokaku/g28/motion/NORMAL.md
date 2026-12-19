# クロージャS2から通常攻撃への復帰

2026-12-16。候補 direct-closure は direct-mantra の通常攻撃復帰と前隙を変更。g28/replay.py の --apk-motion --closure-motion で選択。通常起動、--apk-motion 単独と既存候補は維持。

## 根拠と適用範囲

APK char_4228_closur の Modes/Default/Body/Attack と Modes/S2/Body/Attack は別ノード。ともに _waitForAttackEvent 1、_preDelay 0、_resetCdStrategy 1、_cooldownKey duration。_maxAnimScale は順に −1、1。projectile_chr_closur_logic と projectile_chr_closur_s2_logic はともに _speed 10、_moveType 1。列挙値だけから独立タイマーや発射時刻を確定できない。

G3A05を調整用とした。S2中の録画発光29.056、30.056秒、従来予測29.1、30.1秒。S2終了予測30.267秒のあと録画30.923、31.890、32.940、33.840秒。通常攻撃が終了直後から開始可能と仮定し、1秒周期の位相中央値を丸めて19Fと推定。closure_phase.jsonに出典を記録。これは復帰演出を含む可能性がある実効値。攻撃開始を映像から直接特定していない。

S2発動時に通常攻撃の再開可能時刻を保持し、終了時はその時刻と現在時刻の遅い側を使う。スタン中または攻撃準備中なら復帰で既存クールタイムを短縮しない。S2装備時の通常攻撃に限って19Fを攻速補正して適用。S2中、他スキル、弾速、発射失敗時の再攻撃ルールはそのまま。時刻、座標、敵個体による戦闘補正はない。

G3A05で旧候補は35.067秒の標的死亡後35.1秒に発射失敗。新候補は34.9秒に発射でき、35.9秒に次を発射。実機の発光は34.85、35.85秒。63.353秒の発射と約5F後の着弾は予測63.167、63.333秒でともに約5.6F早い。以前は約12.6F早かった。57秒付近で時計の差が変わる問題は CLOSURE.md を参照。

## 録画の比較

31〜68秒の共通発射候補の絶対誤差中央値 / P90、単位F。対応方法は CLOSURE.md と同じ。元動画は1600×900の発射点付近を縮小して計測。G3系は既存画像。時刻区間・画面領域は検証専用。

|録画|共通数|direct-mantra|direct-closure|
|---|---:|---:|---:|
|G3A03、04、05（調整含む）|83|7.80 / 12.59|3.10 / 5.59|
|B01|28|9.24 / 11.31|3.66 / 4.38|
|G01|29|7.75 / 12.61|1.19 / 5.61|
|C01|29|6.12 / 11.15|3.60 / 4.91|
|F01|28|11.32 / 12.67|1.00 / 5.67|
|未調整4本合計|114|8.00 / 12.59|3.55 / 5.59|

未調整4本の発光候補117、旧候補122発中114対応、新候補116発中116対応。C01の余分な発光1件は同定できていない。31〜39秒の26件は6.75 / 10.57から0.90 / 2.59、45〜58秒の48件は6.76 / 11.44から3.06 / 4.90、58〜68秒の40件は11.70 / 13.67から4.70 / 6.67へ変化。4本ともクロージャの初回スキル時刻は同じで、異なる初動の証明にはならない。発光と内部発射の差、画像欠落や誤検出があり、全弾の標的と着弾は未確定。

38チャートの操作成立は両方25件。チャート別の成立、初回入力エラー、勝敗、初回侵入時刻は不変。8件で侵入時の残HPが最大8変化。共通1645観測点で撃破数とDPの絶対誤差合計は旧版164と1391、direct-mantraとdirect-closureはいずれも155と1320。38件の計測時間合計は前回40.04秒、今回36.59秒。並行処理の負荷が異なり速度向上は判定しない。後半の勝敗予測や未知の初動に対する改善は未確認。

## 再現

実験ディレクトリの既存環境。再計測時は空の出力先を使う。markers-*.json があれば画素数のみ再利用する。

~~~powershell
$d = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
python -B -X utf8 g28/motion/closure_phase.py "$d/closure_phase.json"
python -B -X utf8 g28/motion/closure_clock.py "$d/closure_clock.json"
python -B -X utf8 g28/motion/closure_validation.py "$d"
foreach ($m in 'direct-mantra','direct-closure') {
  python -B -X utf8 g28/motion/benchmark.py $m "$d/$m.json"
  python -B -X utf8 g28/motion/prefix.py $m "$d/$m-prefix.json"
}
python -B -X utf8 g28/motion/paired_motion.py "$d/paired.json" "$d/direct-mantra-prefix.json" "$d/direct-closure-prefix.json"
python -B -X utf8 g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-closure "$d/closure.html"
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

前隙再抽出のSHA256一致。83+9+5件成功。比較HTMLはローカル画像を参照し、Nodeで描画処理と画像参照を確認した。
