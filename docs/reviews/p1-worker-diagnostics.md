# BUG-P1-001: 子終了診断のレビューと検証

2026-11-05（日本時間）。対象P1.2。P1.1の人間レビュー/実機TEST-001で新たに判明した不備の修正。実機の異常終了原因そのものは未確定。

## 8工程の位置

1. [8項目の修正計画](../plans/p1-worker-diagnostics.md)を作成。
2. 独立の実装担当と契約・テスト/安全性担当が計画をレビュー。
3. 期待値へstageの限界、期限/中断時の終了コード、保存/読込失敗、秘密の例外型を追加。
4. 終了コード・stage・例外分類・構造検査を実装。
5. Redを確認して修正。全67ホスト試験を主担当が実行し通過。
6. 最大3周の独立レビューを終了。最終回は両担当が追加診断13試験を独立実行し通過。未解決の重大指摘なし。
7. 修正版と未検証事項をユーザーへ提示。TEST-002は未実行。
8. 構造検査は親子共通関数へまとめ、回帰試験で確認。人間/実機での確認後の工程完了とは扱わない。

## 第1周: 計画・期待値

- stageは最後に永続化できた開始前の地点であり、故障原因そのものではない。
- 期限/Ctrl+Cと回収後のreturncode/signalを分ける。128+Nをシグナルと推測しない。
- 子の初report読込失敗、3地点のcheckpoint保存失敗、Popen失敗を区別する。
- 親がreportを読めない際は初期件数へ戻ったことを明示する。表示0/12だけで実際の未実行を断定しない。
- 例外メッセージ・任意クラス名を保存しない。stdout/stderr/reportを検査する。

上記を計画と試験へ反映。

## 第2周: 実装レビュー

両担当が、JSONとして有効な破損report（例: `{}`）で親/子の最終化がKeyErrorになり診断を失う問題を独立再現。契約担当P1・実装担当P2の指摘として受領し、修正必須とした。

親子共通のread_checkpointで4MiB上限、有限数、start_ns、status、worker.stage、予定行数、trial/variant/status、時刻の型、画像分類、events型を検証するよう修正。不正な場合、親は初期reportへ戻して終了コードとreport_read_errorを残し、子は予約終了コード74と固定文を返す。

## 第3周: 最終レビュー

両担当が新規診断13試験を独立実行して通過。契約担当は前回の破損例も再注入し、終了コード23と読込エラーが保存されることを確認。追加の重大指摘なし。独立担当が全67件を実行したとは記録しない。全67件の結果は主担当の[実行ログ](https://github.com/shuhei0720/necrogold-automation/blob/test177-build5062/docs/validation/p1-worker-tests.txt)を根拠とする。

## Red / Green

- [最初のRed](https://github.com/shuhei0720/necrogold-automation/blob/test177-build5062/docs/validation/p1-worker-red.txt): オプション引数だけの足場を追加した旧動作に対し、exit23・SIGTERM・SIGSEGV・stage・正常exit0の診断不足で5件のassert失敗を観測。起動失敗の1ERRORは振る舞いRedに数えない。
- [構造破損のRed](https://github.com/shuhei0720/necrogold-automation/blob/test177-build5062/docs/validation/p1-worker-structure-red.txt): 複数の不正構造で最終化不能/予約終了コードを返せないことを確認。未捕捉エラーとassert失敗を区別して保存。
- Green: 全67件通過。既存の通信/デコード/保存中の期限・Ctrl+Cの6ケースも、回収後SIGKILLと元の停止理由を併記することを確認。
- フィクスチャの正しいreport件数3に対しCLI既定12だった箇所は、`--samples 3`で一致させた。出力期待値を緩めていない。

## 未検証

実際のiSH/Python3.9とnative暗号での修正効果、TEST-001の終了原因、取得の鮮度/速度、直接ポーズ解除、移動と商品判定、実ゲームE2E、人より速い周回は未検証。Python3.9は構文確認のみ。ネイティブ様の異常終了はホスト子プロセスへのSIGSEGV故障注入であり、実機のクラッシュ原因を再現したと称さない。
