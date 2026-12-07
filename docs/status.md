# 最新状態

更新: 2026-12-07（日本時間）。TEST133・診断用TEST126/build5011。CODE `3cbb04c` / CI `47807010217/#11`。[計画](plans/test133-retention-witness-diagnostic.md)・[検証](reviews/test133-retention-witness-diagnostic.md)。

5010の実機はretention_changedで停止、整理未完了。元/隔離folder・残存fileと差分項目を表示する診断だけを追加。拒否判断と記録保持は同じ。実機の差異・原因・修復は未確認。

[IPA・source・照会手順](../README.md)。Stop Server→IPA上書き→LoopCtrl完全終了→開き直してStart Server。既存 `~/necro-test132-build5010/` でread-only prepareを照会し、結果画面を返却。client bytesは同一、通常周回shellは今回起動しない。

host11／実Py3.9の52／native151の正式結果 host11・実Python3.9の52・native151成功。IPA・全source/native37/profile3/全9Mach-O照合 原IPA・全1375source/native37/profile3/全9Mach-O照合済み、固定公開の照合結果は後続記録へ。sourceは文書4件のみの直接子。ゲーム到達・整理完了は未受入。
