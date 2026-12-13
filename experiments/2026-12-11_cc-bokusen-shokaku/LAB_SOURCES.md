# 既存資産調査　2026-12-13

GitHubの更新日は公開APIの pushed_at の日付。更新があっても対象ステージの実装済みを意味しない。ライセンスは公開表示の確認に限り、コードとゲームデータの扱いを分けた。外部エンジンのコードや画像は取り込んでいない。

|資産|更新・対応|ライセンス表示・評価と利用方法|
|---|---|---|
|[ArknightsAssets](https://github.com/ArknightsAssets/ArknightsGamedata) / [JP実データ](https://github.com/ArknightsAssets/ArknightsGamedata/blob/master/jp/gamedata/levels/obt/crisis/v2/level_crisis_v2_05-01.json)|12/11、JP・CN等を自動収集|APIにライセンス表示なし。JSON直読可。ローカルJP版の経路・出現・地形・敵上書きを採用。crisis_v2_table のシーズン5は確認、選択契約一式は復元できない。|
|[Kengxxiao](https://github.com/Kengxxiao/ArknightsGameData)|12/09、zh_CN|APIにライセンス表示なし。中国版JSONの差分照合用。日本版との配信差に注意。|
|[PRTS.Map](https://mapcn.ark-nights.com/) / [Gacha.gg](https://www.gacha.gg/arknights/stages)|PRTS.Map 0.49.69、英語ビューアは版不明|前者は非公開ソース。後者は経路と敵の視認に便利。双方とも再利用条件、JP契約反映、安定した機械API未確認。|
|[ArknightsMapViewer](https://github.com/winny727/ArknightsMapViewer)|10/30、READMEの版は0.5 (2025-10-16)|GPL-3.0。外部マップと敵データを読むGUI。形式変更リスクが明記されている。経路の目視照合候補、バッチ処理は既存Pythonを採用。|
|[Universal Engine](https://github.com/ArknightsDevs/Arknights-Universal-Engine) / [wave仕様](https://github.com/ArknightsDevs/Arknights-Universal-Engine/blob/main/docs/spec/waves.md)|12/10、ブラウザとNode、30fps|GPL-3.0表示。仕様・テスト・乱数管理が充実。敵固有能力・装置は開発中。既存seven_stage.schedulerの参考仕様を継承。対象の印字・檻の一致は未確認。|
|[Arknights-Simulator](https://github.com/WardTrapXFog/Arknights-Simulator)|10/30、AUEを用いたサンドボックス・配置・ステージ編集|GPL-3.0。npmで起動、対話的な盤面検証候補。JP 05-01、育成値注入、ヘッドレス反復は未確認。|
|[明日方舟 伤害计算器](https://www.mikuai.world/)|版・更新日不明|計算過程を表示、単発とスキル総量の手検証向き。再利用許諾、API、麻痺と神経損傷の連携は未確認。撃破数の予測には使わない。|
|[AstesiaBot](https://astesiabot.com/mcp)|今回取得・既存キャッシュ混在、版固定なし|operator_profile と敵キャッシュの構造化値を採用。プロファイルは育成値指定可。素質反映後DPSは別計算。配布ライセンス未確認。|
|[PRTS 涤墨作战](https://prts.wiki/w/危机合约/涤墨作战/大炎_墨染书阁_任务地图) / [日本版攻略Wiki](https://arknights.wikiru.jp/index.php)|中国版契約と日本版イベント日程|契約候補と用語照合。選択中の契約は実機優先。ページ本文再利用条件・構造化API未確認。|

実装はシミュレータの規模より、既存台本の戦闘秒、同じ座標、失敗ログへの接続を優先した。将来の戦闘エンジン採用条件は同じ初期配置・出現表・印字判定・檻生成の回帰ケースを通せること。

## 追加調査　録画との照合と攻撃可能時間

日本語のDPS計算、英語のstage simulatorと配置、中国語の明日方舟关卡模拟器・伤害计算器を追加検索。表示やREADMEから確認できない項目は未確認とした。

- [Arkpedia Stage Simulator](https://github.com/arkpedia/arkpedia-stage-simulator) は英語README、GPL-3.0-or-later、Nodeのローカルサーバ、ブラウザ検証、TR-15リプレイ、ダメージ種別の集計を提供。データと生成物の出所を分離しテスト手順も掲載。支援を12枠の外で扱う標準仕様が今回の7人制限と異なる。更新日・JP危機契約05-01の完全対応は未確認。記録固定による回帰テストを参考にし、実行コードは取り込まなかった。
- [ArknightsDamageCurve](https://github.com/FallCicada/ArknightsDamageCurve) は中国語・英語のPythonスクリプト。曲線を生成する小規模実装。ライセンス、更新日、今回のオペレーターと元素処理への対応を確認できず、一般のダメージ曲線から撃破を推定しない。
- [ゲームルーデンスの日本語DPS計算](https://gameludens.com/tool/arknightsdps/) は日本語検索から見つけた補助資料。本文の自動取得、安定API、対応版、ライセンスは未確認。依存から除外。
- AstesiaBotのenemy_detailで挟潮・来の術・遠距離、旺財の銅貨、浪裏玄跳の文字化、操戈の強化を照合。operator_profileでスズランS3、バグパイプのXモジュール、Lancet-2の枠消費除外も確認。実際の配置費とSP挙動には端末記録を併用。外部取得なしの再現用に数値・幾何だけを保持した。
