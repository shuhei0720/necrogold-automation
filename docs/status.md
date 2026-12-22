# 最新状態

2026-12-23（日本時間）のTEST162（build5047、`test162-build5047`）。TEST161の停止4・見送り1を3つの一般規則で直した: 絵が動かない間は未送信の一歩を止めず取り下げて計画し直す、入口の奥の床が見えれば入口へ1回押す、壁のすぐ下の床は正面の掛からない帯で読む（[計画](plans/test162-unsent-replan-mouth-wall-face.md)・[レビュー](reviews/test162-unsent-replan-review.md)）。iPhone上は未確認。

- TEST161（build5046）: 最初の一歩の確認も1つのマスの規則、行き先が読めない1枚は送らず最大2拍待つ。[計画](plans/test161-initial-still-view-unreadable-dest.md)
- TEST144（ユーザー指示2件）: 商品列の端が見えなければ店内へ1歩入る。区切りの周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN（上の経路の取り直しが不明で止める作り）、TEST153計画5節（保存の予約の見積り・端末に残る記録）。

次: TEST162の受領（TEST161は39回中34回が商品の確認まで到達、[台帳](device-tests/README.md)）。残り: 読めない行き先を続きの一歩の外へ（TEST161計画6節）、続けてよい形の一覧の削除（TEST162計画8節）、特例の整理（ユーザー判断2026-12-14、TEST149計画5節）。
