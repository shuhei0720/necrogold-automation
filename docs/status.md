# 最新状態

更新: 2026-12-07（日本時間）。TEST126/build5010（TEST132）、CODE `afd5d62` / CI `47782037416/#10`。[計画](plans/test132-startup-disposition.md)・[検証](reviews/test132-startup-disposition.md)。

起動をACK/metadata確認へ限定し、failedが先行guardに隠れる経路を修正。今回・未回収・不明とZIP/控えを保持。実機のaccepted128件の停止条件と改善は未確認。

[IPA・source・iSH手順](../README.md)。両方更新→LoopCtrl完全終了→再起動→Start Server。新規 `~/necro-test132-build5010/`、入口 `sh test_126_retained.sh --until-target`。

host11／実Py3.9の52／native148成功。原IPA・全1373file/native37/profile3/全9Mach-O照合済み。SOURCE `5ed9f5b`、release472047128/publisher47788372158。固定3assetの匿名全GET・全bytes/SHA/CRC・tag一致確認済み。初回RS→全商品→RS/次回・整理時間は未受入。今回の `runtime/test-126-*.zip` 全件を返却。

作業中: [TEST133](plans/test133-retention-witness-diagnostic.md)。5010でretention_changedを実観測。比較対象・fieldを特定する診断を追加中、整理未完了。
