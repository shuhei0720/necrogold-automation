# 最新状態

更新: 2026-12-07（日本時間）。TEST133・診断用TEST126/build5011。CODE `3cbb04c` / CI `47807010217/#11`。[計画](plans/test133-retention-witness-diagnostic.md)・[検証](reviews/test133-retention-witness-diagnostic.md)。

5010実機はretention_changedで停止。元/隔離folder・残存fileと差分fieldを表示する診断を追加。拒否判断・記録保持は同じ。整理の修復は未完了、実機field未取得。

[IPA・source・照会手順](../README.md)。Stop Server→IPA上書き→LoopCtrl完全終了→開き直してStart Server。既存 `~/necro-test132-build5010/` でread-only prepareを照会し、結果画面を返却。client114file同一、今回はゲームを開始しない。

host11／実Py3.9の52／native151成功。原IPA・全1375source/native37/profile3/全9Mach-O照合済み。SOURCE `9e61245`、release472202158/publisher47810850119。固定3assetの匿名全GET・原本全bytes/SHA/CRC・tag一致を確認。診断結果・整理完了・ゲーム到達は実機未受入。
