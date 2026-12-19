# 右の浪裏玄跳と操戈、トラゴーディアの3回の攻撃

2026-12-16。WRITER_TURN.mdの続き。既定は維持。全体回帰と未解決の標的差がありGoal未達。

## 先に分かれたイベント

D02の通常再生で、右の魚と挟潮・来の二択という前提を見直した。110.3秒から操戈付近の神経損傷の輪が左へ進み、113.5秒付近に左の檻付近で紫の発光。6042コマには剣を持った兵が左の檻より左に見える。6076コマで麻痺の印と発光、6090コマで暗い影。消失原因や同じ個体かは確定しない。

body-stampでは111.033秒に操戈が挟潮・来に、111.733秒に次の操戈が左の魚に吸収される。insetでは111.233秒に先行する操戈が左の魚に吸収され、後続が残る。113.3秒にこの兵が選ばれ、113.5秒の命中で挟潮・来への損傷は直撃から周囲に変わる。爆発は113.50→113.77秒。右檻の初被弾と消失は113.87→114.13秒、114.20→114.47秒。録画のバーは114.152秒に現れ114.450秒に消える。初回消失が破壊・再生成・回復のいずれかは分からない。116.72秒の再出現は未解決。

## 独立の映像測定

D02で領域を決めD03、A05、G01、F01、A04、C01にも適用。既存の繰り返し検証群。条件付き入力not_before。戦闘に録画の座標・時刻・個体番号を使っていない。

- right_fish.pyは上段105.3〜106.95秒の魚の姿勢を同じ録画の中央113.05〜113.60秒に照合。速度0.6、出現102.8秒、上段Y=0、中央Y=3を仮定した相対計測。時刻差のばらつきと回帰残差で不安定な対応を除外。拡大率1.10で各14〜17点、113.30秒の横座標6.349〜6.430、中央値6.388。速度の絶対値0.586〜0.614。body-stamp、inset、trimmedのX=6.274は約0.11マス左。soldier-areaは6.154。倍率1.05、1.15でも7本で測定できたが、上段の原点やパースの系統誤差は残る。魚を先に進めて優先順位を上げる裏付けは得られなかった。
- escort_motion.pyはD02の5870コマの輪を見本に110.3〜111.3秒の移動を計測。縦−19pxを仮定。横速度−0.492〜−0.481、縦速度−0.122〜−0.106マス毎秒。前回の斜め移動のままでは説明しにくい。初期の切り出しX=815〜1059は発光の左側を欠くため、初撃の横ずれ84.7→4.6pxは採用しない。
- escort_hits.pyは3周期共通のX=680〜1099、Y=360〜469で紫成分が2画像連続で2000画素を超えた先頭を選ぶ。横位置は2画像の紫画素X中央値の平均。予測は盤面位置を既存の射影で画面に変換。標的中心、演出、地面の投影は一致するとは限らない。全7本21点で対応。時間誤差の絶対値の中央値/P90は各候補で順に1.05/2.43F、2.48/3.33F、1.55/2.91F。違う対象への攻撃も含み、全攻撃の達成判定には使えない。

|候補|113秒台 横ずれ中央値px|115秒台|116秒台|右檻の初出現・消失・再出現が各5F以内 /7|120秒まで入力成立 /7|
|---|---:|---:|---:|---|---:|
|body-stamp|104.56|142.11|163.21|0・0・0|6|
|inset|26.74|17.02|261.15|7・7・0|1|
|inset-cage|14.95|143.20|162.12|7・7・0|4|
|trimmed|20.55|30.19|162.12|7・7・0|1|
|trimmed-cage|18.60|143.20|162.12|7・7・0|3|

insetの2回目は4本で操戈、3本で抜山を予測。横ずれP90は126.75px。3回目は全7本で操戈のまま。D02の操戈への神経損傷の初回は実機の輪が出た110.3秒より遅い111.9秒。次はこの1回分の欠落と115秒台の麻痺・消失を検証する。ターゲット一致を発光だけで判定しない。

## 処理と根拠

insetはbody-stampの開けた2×3の斜め移動で直後に逆軸へ折れる場合、既存の進入余白を使って中間点を内側に置く。必須経由地と壁判定、残距離の更新は維持。trimmedはさらに斜め進入で短くなった元2マスの直線でも内角の余白を保つ。移動経路の仮説。-cageは既存block_soldierを有効にする。通常ブロックにも影響し、檻だけの試験ではない。明示設定を優先。astesiabot enemy_detailで操戈の基本設定に上限3と範囲0.8を確認。実験では従来の相手半径0.1込みの判定を維持。ステージ固有能力値を外部基本値で上書きしていない。

## 固定38件の回帰

|候補|入力成立|全1946点 撃破数MAE|DP MAE|共通1604点 撃破絶対誤差合計|DP合計誤差|枠合計誤差|
|---|---:|---:|---:|---:|---:|---:|
|body-stamp|19|0.27133|0.88592|154|777|52|
|inset|18|0.31860|1.14594|148|777|56|
|inset-cage|19|0.30113|1.04265|152|777|54|
|trimmed|18|0.34018|1.17626|148|777|56|
|trimmed-cage|19|0.32014|1.06783|152|777|54|

全点は不成立後を含む。共通成立中holdout178点の撃破絶対誤差は7→5、枠は0→2。未知チャートの改善は未証明。全体で有力なtileの25件成立、撃破数MAE 0.13720には届かない。

## 再現

実験ディレクトリの既存環境で実行。観測JSONは新しい名前を使うと録画から計測する。比較GUIはnerve_view.pyでescort_flashes.jsonを表示。出力のA05はinset、117.5秒まで、ローカル録画キャッシュを参照。Nodeの模擬DOMで3マーカーと4860画像への参照、コマ送りを確認。ブラウザの外観は未確認。

~~~powershell
python -B -X utf8 g28/motion/right_fish.py right128.json direct-body-stamp direct-inset direct-trimmed direct-soldier-area
python -B -X utf8 g28/motion/escort_motion.py escort128.json escort128-report.json direct-body-stamp direct-inset direct-inset-cage direct-soldier-cage
python -B -X utf8 g28/motion/escort_hits.py hits128.json hits128-report.json direct-body-stamp direct-inset direct-inset-cage direct-trimmed direct-trimmed-cage
foreach ($m in 'body-stamp','inset','inset-cage','trimmed','trimmed-cage') {
  python -B -X utf8 g28/motion/benchmark.py "direct-$m" "$m-benchmark.json"
  python -B -X utf8 g28/motion/prefix.py "direct-$m" "$m-prefix.json"
}
python -B -X utf8 g28/motion/paired_motion.py paired-turn128.json body-stamp-prefix.json inset-prefix.json inset-cage-prefix.json trimmed-prefix.json trimmed-cage-prefix.json
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

200+9+5テスト成功。追跡済み対象のgit diff --check成功。
