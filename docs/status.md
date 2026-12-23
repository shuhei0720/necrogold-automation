# 最新状態

2026-12-23（日本時間）にTEST163（build5048、`test163-build5048`）を受領。31回中24回が商品の確認まで到達、停止は `crack` 3（利用者が全部「正解」）・`movement` 1・`goods` 1・`screen` 1・`geometry` 1（通知、対象外）。[台帳](device-tests/README.md)

- TEST164（build5049、`test164-build5049`）: 割れ目の壁（1番硬い壁/土壁）は即リスタート、周1・6・7の停止の修正。[計画](plans/test164-crack-restart-settled-goods-doorway.md)・[レビュー](reviews/test164-crack-restart-settled-goods-doorway-review.md)
- TEST163: 待ちの揺れた1枚・遅れた判定の取り直し・割れ目の判定。[計画](plans/test163-idle-band-late-retake-crack.md)
- TEST162: 取り下げて計画し直す・入口の奥の床・壁のすぐ下の床。[計画](plans/test162-unsent-replan-mouth-wall-face.md)
- TEST144: 商品列の端が見えなければ店内へ1歩。区切りの周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN、TEST153計画5節（保存の見積り・端末に残る記録）。

次: TEST164の実機試験の受領。残り: 読めない行き先（TEST161計画6節）、続けてよい形の一覧の削除（TEST162計画8節）、特例の整理（TEST149計画5節）。
