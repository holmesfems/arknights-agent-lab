# g28 戦闘モデル更新 2026-12-16

## 起動と適用範囲

墨染めの書閣は g28/replay.py、motion/viewer.py の main、review_pair.py の current、seed_review.py で direct-contact3 を標準とした。旧版を要求する場合は replay.py --previous-motion、以前の --apk-motion 単独相当は --retry-motion、モーション指定なしの旧起動は --classic。以前の検証用クラスと個別実験は引き続き明示指定できる。独自の呼び出しでは motion.modes.configure(ローカル派生クラス,"direct-contact3") を使う。旧版の比較は direct-local-bounce-transition。裸の Battle や replay.install() だけでは新モードに切り替わらない。

通常弾はユーザー提供の仕様により着弾時の同じ配置個体の攻撃力を参照する。撤退・死亡時は発射時の値に戻す仮説。再配置個体を参照しない。攻撃倍率・効果は発射側の攻撃データを保持。attack_phase が release の場合と倍率適用済みのマントラ跳躍は保存値。敵の術弾とコインにも現在攻撃力を使う仮説を適用。コイン倍率は一度のみ。詳細ログの power_sample は個別補正前の値。ダメージの内部精度は維持。

追尾は移動前の標的位置を参照する。通常の新規ブロックは3F周期、直前変位から最大2F先を推定し、配置時・中心距離0.5以内は即時判定。直前変位0.25マス以上は急な位置変更とみなし推定を行わない。新規接触時は敵の新しい攻撃を1F保留する。檻・壁・トークンは固有判定を維持。これらはCE-6の観察を基にした仮説。標的消失時の再試行、スタン中断時のクールタイム維持は従来から有効。direct-impact は攻撃力、direct-guide はさらに追尾、direct-contact3 はさらに接触、direct-ce6 はさらに空振り索敵3F周期を有効化する。

CE-6 は g28/ce6/combat.py の通常起動または CE.current() で利用。旧実験の CE() は保存し、CLI では --legacy で再生可能。FORWARD の設定と既に重なった敵の即時判定を有効化。ホルンの発射位置、投影、リィンや弦驚の探索条件はこのステージの検証値。攻撃前隙中に接触を常時即決する --wind-contact はリィンとベースラインの被弾が2〜3F遅れるため検証用。ホルンS2停止斉射は発射時保存。手動スキルの1F差は全スキル共通の補正にはしていない。

## 墨染めの書閣

同じ38録画、1946観測点で比較した。各点の撃破数・DPの平均絶対誤差と配置枠一致率を集計。ゲーム内の発射・着弾時刻誤差とは別の指標。旧版と標準版は38本すべてでこれらの指標と valid 判定が一致。valid は25/38、first_error ありは9/38。未解決の操作不成立を含む。5群の丸め済み集計を観測点数で加重した概算。

|モード|撃破数誤差|DP誤差|配置枠一致率|valid|計測秒合計|
|---|---:|---:|---:|---:|---:|
|旧版|0.13361|0.46609|97.43%|25|41.23|
|標準|0.13361|0.46609|97.43%|25|43.06|
|全員の空振り索敵も3F|0.13206|0.46711|97.43%|24|42.40|

各モード同時実行1回のため実行時間は参考値。全員の空振り索敵を3Fにした場合はD03の撃破数誤差が0.25806から0.20968へ減った一方、E03の87.25秒に装置のコスト不足が新規発生。--ce6-motion で切替可能。録画ごとの切替は行わない。

A04とD02の条件付き再生ではイネスの弾が24.5667秒にスキル終了後の攻撃力337.0を参照。発射時707.7を使った旧版のダメージ16.55が9.14に変化。これは計算結果で実機内部値は未確認。140秒までの録画操作行で撃破数一致はA04が両版72/86、D02が両版70/85。最初の不一致は各119.44秒、98.42秒。過去のA04 HTMLとは119.66秒の檻撤退入力が異なるため今回再生成したペアを使う。今回の変更による総合精度改善や未見チャートでの無回帰は未確認。

## CE-6

plan.json の初回弦驚23Fを保持。4録画の観測代表値22Fも別途確認し、どちらでも自動は41撃破・漏れ0で5219F、最後の1操作省略は40撃破・漏れ1で5832F、3操作省略は40撃破・漏れ1で6012F。これらは予測終了フレーム。4録画は同じ自動指揮からの派生。テストの期待値は回帰検知にのみ使う。

## 再現手順

実験ディレクトリから実行する。Python環境には既存の検証用依存関係とローカル録画が必要。比較GUIの出力先には新しいディレクトリを指定する。

~~~powershell
$env:PYTHONPATH='g28;.'
python -B g28/replay.py g28/plans/center.json --until 30
python -B g28/ce6/combat.py
python -B -m unittest discover -s g28/ce6 -p 'test_*.py'
$env:PYTHONPATH='g28/motion;g28;.'
python -B -m unittest discover -s g28/motion -p 'test_*.py'
python -B g28/motion/benchmark.py direct-local-bounce-transition before.json
python -B g28/motion/benchmark.py direct-contact3 current.json
python -B g28/motion/benchmark.py direct-ce6 search3.json
python -B g28/motion/review_pair.py new-review A04
python -B g28/motion/review_pair.py new-review D02
~~~

確認済みのテストは危機契約252件、CE-6が40件。

