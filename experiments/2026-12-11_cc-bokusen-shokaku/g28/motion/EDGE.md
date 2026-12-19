# ウァンの石の境界と2回のHP減少　2026-12-16

## 戦闘モデル

direct-contact を基に direct-edge を追加。g28/replay.py の --apk-motion --edge-motion で選択する。石の攻撃線との距離を既存の半幅以下と判定する際、移動計算と減算で生じる浮動小数点誤差を絶対値1e−12マスまで許容。線の長さ、索敵周期、減速、攻撃力、起爆マスの条件は維持。既定では無効。半幅0.7は既存モデルの仮説でAPKの確定値ではない。

D02の34.4秒は9.700000000000001−9が0.7を超え、2体目の挟潮・来が減速を受けない。境界を含めると同じ個体が108.69秒に(7,1.617)から(6.676,2.586)に変化。これで後の手動石のマスに敵が入り、2個が続けて発動する。D03の4投目はD02より早く、境界の外なので変化なし。これはシミュレータ上の連鎖。34秒の実機での当該個体への命中は未確定。

## 録画

stone_pairs.py がhorse_againからflockまでの通常再生を抽出。画面右の横方向の発光を基準に、手前の敵群で重なる2本のHPバーを水平走査する。橙色の幅が両方で2px以上縮んだ状態が連続2枚続く最初の画像を記録。登場時刻や測定領域は録画用で、戦闘実装では使わない。元動画と画像は出力しない。

|録画|HP減少の表示時刻 秒|画像番号|上段 / 下段の幅 px|表示差 F|capture / contact / edge の起爆間隔 F|
|---|---|---|---|---:|---:|
|D02|108.5584 → 108.6237|5755 → 5757|52→48→46 / 48→44→40|2|54 / 59 / 2|
|D03|108.4899 → 108.6223|5734 → 5738|52→48→46 / 46→42→40|4|54 / 59 / 59|
|G01|108.5566 → 108.6238|5725 → 5727|52→50→46 / 48→44→42|2|54 / 2 / 2|

D02とG01のedgeは108.7000秒と108.7667秒で、ともに表示より約4.3F遅い。表示の量子化、映像圧縮、操作と再開時計のずれがあり、特にD03では2px程度の揺れで検出が遅れる。2回のHP減少と横方向の発光は連続命中と整合するが、バーの個体、攻撃者、手動石と素質石の順は確定できない。G01は事後に確認した未調整群。3本とも操作の共通部分が長い。

## 回帰

38チャートの操作成立25件で変化なし。old、direct-retry、direct-contact、direct-edge の共通有効1645点で、撃破数の絶対誤差合計は順に164、157、155、156。DPは1391、1184、1320、1320。未調整186点は撃破数10で全て同じ。CONTACT.mdの1637点とは比較に入れたモデルが異なる。操作不成立後も含む1946点でcontact→edgeの撃破数誤差は284→273だが、採用判断には使わない。

D02の16体目は−17.03→−65.03F、17体目は+98.23→+132.22F。contactで140.70秒に漏れ、edgeでは141.32秒のドローン配置でDP不足。後続の強制続行による漏れは実績に数えない。D03は119.66秒の檻がない。G01は変化なし。次に調べるのは石の前から異なる3体の順序と位置、神経損傷の範囲と捕捉。一定時間の加減で補正していない。

A05の9組の絶対誤差中央値 / P90 は発射1.66 / 12.59F、着弾2.34 / 14F。トラゴーディアS3の12件は3.457 / 4.202F、別7本のイネスS2の81件は2.963 / 6.473F。精度目標は未達。テスト59+9+5件合格。A05比較HTMLの読込と録画画像参照をNodeで確認。ローカルの録画キャッシュが必要。

## 再現手順

実験ディレクトリの既存環境で実行する。画像解析にはOpenCVとNumPyを使用。

~~~powershell
$d = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
python -B -X utf8 g28/motion/stone_pairs.py "$d/pairs.json"
python -B -X utf8 g28/motion/middle_counter.py "$d/middle.json"
foreach ($m in 'direct-retry','direct-contact','direct-edge') {
  python -B -X utf8 g28/motion/benchmark.py $m "$d/$m.json"
  python -B -X utf8 g28/motion/recount.py "$d/$m.json"
  python -B -X utf8 g28/motion/prefix.py $m "$d/$m-prefix.json"
}
python -B -X utf8 g28/motion/paired_motion.py "$d/paired.json" "$d/direct-retry-prefix.json" "$d/direct-contact-prefix.json" "$d/direct-edge-prefix.json"
python -B -X utf8 g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-edge "$d/edge.html"
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~
