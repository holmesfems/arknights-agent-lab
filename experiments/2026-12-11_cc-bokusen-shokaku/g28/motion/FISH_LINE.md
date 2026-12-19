# ウァンの2連続命中と浪裏玄跳　2026-12-16

STAMP_PHASE.md の続き。既定値は変更していない。後半の位置と標的に未解決の差がある。

## 映像から測れたこと

fish_line.py は13本のうち同じ操作がある9本（A05、D02、A04、C01、F01、D03、G01、G3A05、G3A06）で右側まで伸びる横の発光を確認。A01、G3A03、G3A04はこの配置がなく、A03は観測区間不足。画面の下側を通る魚のHPバー候補を原寸のy=492〜509で追跡した。先頭の発光から2.5秒、幅72〜94pxで一意のものに限定。左端+42px、上端−41pxの足元近似から既存の射影を使い、水平位置の傾きを測った。個体識別は近くに別のバーが重なると不確か。回帰は25画像かつ1.5秒以上を要求。

- 横の発光開始は108.622〜108.691秒。速度0.0461〜0.0493マス/秒、回帰残差の標準偏差は最大0.0061マス。2回被弾による下限0.05と整合。単発なら既存モデルは0.30。HPから正確な被弾数は読めず、他の減速を排除した証明でもない。D02とD03の挟潮・来のバー2段階減少はEDGE.mdを参照。
- fish_gate.py は同じ9本で門の黒い影と直後の麻痺アイコンを独立に測定。影は102.700〜102.818秒、アイコンは1〜2録画コマ後。D02のアイコンを参照し、下段での水平移動の傾きは72.92〜73.17px/秒、残差0.43px以下。0.606付近の静止背景の誤検出を避けるため相関0.62超に制限した。内部出現や麻痺付与の時刻と同一とは限らない。
- 102.60秒出現の予測は影より約3〜7F早い。D02の108.656秒はバーから推定x=5.60。石の1発目を108.70秒に受ける直前の予測はx=5.34。出現だけで約0.26マスの差を説明できず、画面基準点、曲がり角と操作時計も要検証。

## 試した仮説

direct-resume は direct-imprint-active に既存の _resume_edge の斜めからの復帰を追加。地形の変化時に新しい軸の進行方向へ既に進んでいるとき、経由不要なマス中心を飛ばす。direct-stone-rank はさらに自動石の候補が複数の敵占有マスなら最短の残経路を優先する。手動マス、配置不可、既存の同順位の方向順、stone_nearest=False、石の起爆周期、威力、減速倍率には変更なし。選択基準は仮説。敵番号や時刻を戦闘コードの条件にしていない。

|候補|横の2石 / 9|魚に0.2秒以内の2発 / 9|固定入力成立 / 38|撃破数MAE|DP MAE|配置枠一致 / 1946|
|---|---:|---:|---:|---:|---:|---:|
|tile|9|7|25|0.13720|0.51131|1889|
|imprint-active|9|7|18|0.20452|0.73381|1810|
|resume|0|0|22|0.17215|0.62539|1892|
|stone-rank|9|9|19|0.21377|0.64543|1843|

前2列は条件付き入力とG3の予測。D02とD03でimprint-activeも2発当たるが、2発目は111.067秒と遅い。stone-rankでは108.70、108.767秒。0.2秒は2〜4Fの観測とコマ欠落を考慮した比較窓。resumeでは石が縦に並ぶ。全体の成立数が増えても、魚が減速せず潜ることで標的が変わるため採用できない。

固定1946点は不成立後の診断も含む。上記4候補の共通成立区間1614点の撃破数絶対誤差合計は順に126、154、159、161、DP 549、688、688、688。既存holdout 178点の撃破数は5、6、11、11、DP全て72。繰り返し測定で完全な未知入力ではない。strict_outcome の時間切れ/入力不成立/敗北は24/11/3、16/16/6、21/15/2、17/14/7、勝利なし。trial.validと別集計。G3A05の117.99秒まで詳細ログ無効で交互6回の中央値はimprint-active 0.377秒、resume 0.373秒、stone-rank 0.374秒。

## 残る差

ice_bb9fbe… はresumeとstone-rankで120.54秒の水影コピーが成立するが、後続のDP不足に移る。D02ではstone-rankが107.10秒にトラゴーディアで魚に直撃を与え、111.10秒に神経損傷を発動し檻を作る。実機は横の発光後も112.6秒付近までバーがゆっくり移動する。早すぎる標的選択、伝播範囲、HPバーと檻の位置対応を区別する必要がある。水影が生き残ることだけでは正しい攻撃順と判定できない。第11撃破は観測3本で新候補とも中央値85.8Fの差が残る。

## 再現手順

実験ディレクトリでローカルの動画・画像キャッシュと既存依存関係を使う。line111.jsonは観測の再利用に対応。再抽出には未使用の出力名を指定する。比較GUIはA05のnot_before入力。模擬DOMでstone-rankの109秒付近の画像切替と4860画像の参照を確認。ブラウザ外観は未確認。回帰テスト162+9+5件合格。

~~~powershell
python g28/motion/fish_line.py line111.json direct-tile direct-imprint-active direct-resume direct-stone-rank
python g28/motion/fish_gate.py line111.json fishgate111.json
foreach ($m in 'tile','imprint-active','resume','stone-rank') {
  python g28/motion/benchmark.py "direct-$m" "$m-benchmark.json"
  python g28/motion/prefix.py "direct-$m" "$m-prefix.json"
}
python g28/motion/paired_motion.py paired-stone111.json tile-prefix.json imprint-active-prefix.json resume-prefix.json stone-rank-prefix.json
python g28/motion/selection_audit.py resume-audit.json direct-resume direct-stone-rank
python g28/motion/viewer.py tile-panel-A05.json A05 117 direct-stone-rank
python -m unittest discover -s g28/motion
python g28/test_revision.py
python g28/test_fish_return.py
~~~

