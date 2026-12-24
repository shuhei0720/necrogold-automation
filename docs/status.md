# 最新状態

2026-12-24（日本時間）にTEST165（build5050）を受領。26回中23回が商品の確認まで到達。原因4件の対策は利用者の了承済みで、TEST166に実装。実機未確認。[台帳](device-tests/README.md)

- TEST166（build5051、`test166-build5051`）: 終わった回を遊んでいる間に保存、扉のマスへ先に入る、ずれは上下左右だけ、リスタート48回。[計画](plans/test166-save-during-play.md)・[レビュー](reviews/test166-save-during-play-review.md)
- TEST165: アプリだけで使う画面、読めなくても続ける仕組み（続けた回の原因は今までどおり直す）。[計画](plans/test165-nonstop-loop-app.md)・[レビュー](reviews/test165-nonstop-loop-app-review.md)
- TEST164: 割れ目の壁（1番硬い壁/土壁）は即リスタート。[計画](plans/test164-crack-restart-settled-goods-doorway.md)
- TEST144: 商品列の端が見えなければ店内へ1歩。区切りの周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN、TEST153計画5節（保存の見積り・端末に残る記録）。

次: TEST166の実機（ポーズの長さ、保存中の入力の遅れ）。残り: 読めない行き先（TEST161計画6節）、続けてよい形の一覧の削除（TEST162計画8節）、特例の整理（TEST149計画5節）。
