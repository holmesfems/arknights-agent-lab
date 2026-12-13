# 追試の独立検証

実験ディレクトリ experiments/2026-12-11_cc-bokusen-shokaku を作業場所にする。Python 3.14。親直下の battle.py は初回評価の凍結物で、今回の入口は g25_next/battle.py。import の混線を避けるため各行を別プロセスで実行する。既存の実戦記録を端末で再生する必要はない。

## 入力確認と検査

```powershell
python -B -X utf8 g25_next/score.py verify
python -B -X utf8 g25_next/check.py --full
python -B -X utf8 -m unittest g25_data_test
python -B -X utf8 g25_next/battle.py D02 --until 175
python -B -X utf8 g25_next/battle.py D02 --until 175 --diagnostic --viewer g25_next/results/D02.html --out g25_next/results/D02_brief.json
```

台帳 lock.json のSHA256は ea13ee38294628e5751faa987908bd8053fa09f07d1c0df74c0ed46a43281349。親の旧版と初回台帳も検査する。今回の check.py は追加9、Claude 8、親の129を同じ予測器で実行し146件成功。データ検査5件は別。Claude原本を直接 unittest 実行すると修復済み4件は expectedFailure のため unexpected success になる。g25_accept.suite はその反転だけを実行時に外して原関数を呼ぶ。3回の檻の汎用テストと、実際のスキルで契約が適用された2回の檻を両方試す。

D02は通常モードで140.7秒に侵入、以後の操作が未完了で valid=false。終了コード2は無効な攻略案を検出したため。診断では時間を延長しても UNKNOWN で、[閲覧用HTML](results/D02.html) はあくまで予測。診断の撃破数や未実行操作を勝利に数えない。探索は valid と outcome を併用する。

## 比較と予測の再現

```powershell
python -B -X utf8 g25_next/score.py development
python -B -X utf8 g25_next/score.py validation
python -B -X utf8 g25_next/score.py secondary --old
python -B -X utf8 g25_next/score.py secondary
python -B -X utf8 g25_next/research.py
python -B -X utf8 g25_next/research.py search
python -B -X utf8 g25_next/results/report.py
```

初回の旧モデル成績は親の g25_results/development_old.json と validation_old.json を使用。追試の採点器でも各分割に --old を付けて照合可能。計算時間以外を比較する。同名の派生出力を更新するので厳密な照合はコピーで行う。report.py は凍結後の表示用で、保存したJSONから表と図のみ作る。研究途中の感度探索は複数版があり、途中のスクリプトを現在のモデルで実行すると当時のデフォルト値と異なる。最終再現用は research.py と results/study.json を使う。

分割時の手順は reserve.py、secondary.py（予定表のみ）、score.py seal、score.py open の順。予約台帳とロックは再発行しない。元の tmp/cc があれば score.py open で予約時ハッシュを点検しながら入力を再抽出できる。初回保留群も今回の追加群も既に開封済みで、次回の未知群に数えない。直下の g25_run50 は別のオペレーター実装を持つ既知成功例の再現実験で、追加群には含めない。

## 次の識別実験案（実行せず）

[初回の実験計画](../G25_VERIFY.md) に追加する。仮説を登録し実施前に予測を固定する。

1. D02と同じ操作で(5,3)の檻解放あり／なし各5回。113〜141秒の魚2体の位置、封鎖、敵の攻撃キャンセルと再捕捉を30fps以上で記録し、#19候補の早期侵入と別の魚の取り違えを分ける。
2. 銀灰先行のイネス影あり／なし各3回。0〜4秒の瞬間残枠と29〜34秒の銀灰HP、敵の攻撃対象、遅延を比較。影の枠消費と初回攻撃力の仮説を分ける。
3. Run 50と同じ入力10回。飛行門と地上門の出現を同じ印字周期で比較し、240秒以降の旺財の停止、銅貨2射、最終2撃破、未実行操作を記録する。機序を調べる少数反復で、10回で勝率を精密に推定できるとはみなさない。


## 13人と追加の可視化

実験ルートで個別に実行する。13人の検証は基準の battle.py を継承しており、少人数の入れ替え実行とはプロセスを分ける。後から出た追加魚を勝利条件に含める比較も contact.py で同時に行う。

```powershell
python -B -X utf8 g25_run50/test_engine.py
python -B -X utf8 g25_run50/test_contact.py
python -B -X utf8 -c "from g25_run50.contact import assess; print(assess(2241)); print(assess(2241,dict(wait_for_extra_fish=True)))"
python -B -X utf8 g25_run50/contact.py
python -B -X utf8 g25_next/results/run50_chart.py
python -B -X utf8 g25_next/results/compare.py D02 water8 battle_results/reduced.json --until 200
```

最後のコマンドは同じ入力を初回と追試の各仮説で評価する。別の計画は実験フォルダからの相対パスで指定する。予測コード固定後の読み取り・比較ツールは results/ に分離した。SVGは[少人数](results/comparison.svg)と[13人](results/run50.svg)。後者の点は実測、階段線は全操作が成立した最初の再検証seed 2038の予測で、典型例を表す線ではない。


残存魚の明細は python -B -X utf8 g25_run50/residual.py、追加魚撃破必須での330秒時間切れ全件の延長は python -B -X utf8 g25_next/results/extend.py で再生成する。前者の [実測との照合](../g25_run50/CONTACT.md) を必ず併読する。
