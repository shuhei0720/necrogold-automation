# 最新状態

2026-12-23（日本時間）にTEST162（build5047、`test162-build5047`）を受領: 41回中39回が商品の確認まで到達（1回は対象の指輪で停止、利用者「正解」）。停止は `screen` 1（周5、拍待ちの1枚の読みの揺れ）・`late` 1（周7、商品の判定が0.66ミリ秒超過）。修正①（未送信の一歩を取り下げて計画し直す）は実機2回で確認。[台帳](device-tests/README.md)

- 了承待ち（製品コード未変更）: 周5・周7の一般規則の案と、追加の要望「1番硬い壁・土壁の割れ目を見たら金壁に関係なくリスタート、石が混ざった壁は続行。まずは停止して判定結果を見せる」。
- TEST162: 取り下げて計画し直す・入口の奥の床・壁のすぐ下の床。[計画](plans/test162-unsent-replan-mouth-wall-face.md)・[レビュー](reviews/test162-unsent-replan-review.md)
- TEST144: 商品列の端が見えなければ店内へ1歩。区切りの周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN、TEST153計画5節（保存の見積り・端末に残る記録）。

次: 了承後にTEST163。残り: 読めない行き先（TEST161計画6節）、続けてよい形の一覧の削除（TEST162計画8節）、特例の整理（TEST149計画5節）。
