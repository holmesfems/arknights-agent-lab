# マントラS3の跳躍待機と標的の消失　2026-12-16

RETAIN_WINDOW.mdの続き。既定の再探索は維持。比較用に2種類の仮説を追加。Goal未達。

## データとモデル

astesiabot operator_profile の char_4204_mantra、特化3 skchr_mantra_3 の blackboard で chain_times=1、interval_projectile_trigger=1.5、atk_scale=1.85、max_trigger_cnt=3、per_active=2 を確認。max_trigger_cntは範囲内スキル発動時の麻痺付与回数。既存battle_ops.jsonのchain_limitをその判定に使用。APKのcharpack/char_4204_mantraのMonoBehaviourを入れ子まで走査しても跳躍の再探索条件は特定できなかった。飛行時間は既存jump_flightの片道0.1秒のまま。通常のS3弾速18を跳躍には転用していない。

- body-stampとtileは次の相手が現れるまで保留。範囲内かつスキル中に再試行。
- chain-lockはbody-stampで超過時に相手を確定。1.5秒間隔の発動時にその相手が消えていれば不成立。移動のみでは確定済みの相手を変えない。
- chain-onceはbody-stampで発動可能時に一度だけ探索。不成立ならその1回を破棄。tile-lockとtile-onceは同じ変更をtileに適用。両案とも再配置・別のS3へ予約を持ち越さない。対象選択条件は既存のまま。録画や個体番号を戦闘処理に使用していない。

## water8

録画の84.58〜89.21秒に仮面の敵が中央から上へ移動。撃破表示は89.812秒に11、90.032秒に12。8fps録画の推定時刻であり、同じ個体という確証やゲーム内部のフレーム精度はない。

body-stampでは78.75秒の麻痺超過から最初の相手を78.87秒に撃破。残った1回を80.27秒以降も持ち越し、84.50秒に別のクヒツムを捉え84.70秒に撃破。新2案は80.27秒で不成立となり、そのクヒツムの撃破は89.867秒に移動。乱数0〜35の36回すべてで同時刻。tile-onceは90.20秒。

右上の麻痺中断が5回の13試行では新2案とも84.05、85.60、88.74、90.62秒の撃破数が実機11、11、11、12に一致。4回の残り23試行では各1体不足。DPは36試行すべてで90.62秒に9→15、実機13。119.68秒の石のDP不足は解消するが、seed 0では122.33秒に水影不足。中央の抜山の予測撃破は87.20→91.23秒で、なお実機の敵影と要照合。この区間では2案の優劣は判別不能。

## 固定38件

全1,946点は操作破綻後を含む。共通1,606点は旧版も含めて全設定が成立中の時刻で、絶対誤差の合計。入力成立はtrial.validを使用。

|候補|入力成立|全点撃破数MAE|全点DP MAE|共通撃破数|共通DP|
|---|---:|---:|---:|---:|---:|
|body-stamp|19|0.27133|0.88592|155|780|
|chain-lock|20|0.28674|0.63464|186|599|
|chain-once|20|0.28366|0.63464|183|599|
|tile|25|0.13720|0.51131|122|554|
|tile-lock|21|0.17112|0.53135|156|598|
|tile-once|21|0.16136|0.49743|154|598|

body-stamp→chain-onceでice群の共通撃破数誤差61→82、DP395→246。holdout群186点は両方13・78で変化なし。tile系列もholdoutは11・78で変化なし。既存の同一群を複数回比較しており未知入力の実証ではない。G3A05の117秒まで、30Hz、詳細ログなし、交互順で各6回の中央値はbody-stamp 0.373秒、chain-once 0.373秒、tile 0.373秒、tile-once 0.374秒。実行環境で変動する。

## 比較GUIと再現

viewerでは通常弾と同じ標的への跳躍着弾で通常弾の軌跡を終了する問題を修正。chain_release、chain_skip、chain_impact、chain_missを表示し、待機・不成立理由、1段目・2段目を区別。敵間の線は補間で実弾道は未確定。出力HTMLはA05のnot_before入力、chain-once、117.5秒まで。ローカルの録画キャッシュを参照。Nodeの模擬DOMで6本の飛行表示、5件の不成立ログを確認。ネイティブブラウザの外観は未確認。

実験ディレクトリの既存環境で実行。下記のほかretain_audit.pyで各設定をwater8、121秒、36回で検証。テストはmotion 190件と追加GUI 2件、revision 9件、fish_return 5件が成功。

~~~powershell
foreach ($m in 'tile','body-stamp','chain-lock','chain-once','tile-lock','tile-once') {
  python -B -X utf8 g28/motion/benchmark.py "direct-$m" "$m-benchmark.json"
  python -B -X utf8 g28/motion/prefix.py "direct-$m" "$m-prefix.json"
}
python -B -X utf8 g28/motion/paired_motion.py paired-chain126.json tile-prefix.json body-stamp-prefix.json chain-lock-prefix.json chain-once-prefix.json tile-lock-prefix.json tile-once-prefix.json
python -B -X utf8 g28/motion/retain_audit.py chain-water8.json water8 direct-chain-once 121 36
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~
